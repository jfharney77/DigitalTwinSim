"""Component catalog: what you actually choose when you configure a Dell Pro
Max Plus for on-device inference, as backend data.

Written for a technically skilled reader who is new to running models
locally: NPU, TOPS, quantization, ONNX, prefill/decode, KV cache, and
mixture-of-experts are all spelled out on first use. Categories map to the
inference-path regions in ``anatomy.py`` via ``region_ids``, and
``tests/test_catalog.py`` enforces that every id resolves.

The ordering is deliberate. The first category is the machine, but the
second is the accelerator card, and every category after it is downstream
of one question the card decides: how big a model fits in memory. That is a
different buying question from the one a workstation usually poses, where
the processor comes first and memory is sized to suit it.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Mobile workstation platform",
        blurb=L(
            standard=(
                "The chassis, and with it the thermal and power envelope that "
                "decides how long a sustained inference run can hold its rate."
            ),
            novice=(
                "The laptop's body. Its size sets how much heat it can get rid "
                "of and how much power it can supply. Those two things decide "
                "how long the AI card can keep working at a steady pace "
                "without slowing down."
            ),
            expert=(
                "The chassis: the thermal and power envelope that sets the "
                "sustained inference rate."
            ),
        ),
        limits="The card ships in the 16-inch Pro Max 16 Plus; an 18-inch option was reported, not documented",
        region_ids=[],
        options=[
            CatalogOption(
                id="promax16plus",
                name="Dell Pro Max 16 Plus",
                summary=(
                    "The 16-inch mobile workstation that introduced the "
                    "enterprise discrete NPU."
                ),
                details=L(
                    standard=(
                        "The machine this twin models: the first mobile "
                        "workstation to ship an enterprise-grade discrete "
                        "Neural Processing Unit — "
                        + term("discrete NPU", "a dedicated inference accelerator with its own memory, rather than a share of the CPU's")
                        + ". It is a full workstation in every other respect, "
                          "so it is a reasonable primary machine that happens "
                          "to be able to run a 109-billion-parameter model on "
                          "a plane. It was shown at Dell Technologies World in "
                          "May 2025 and shipped on 20 November 2025 with "
                          "Ubuntu 24.04 LTS; Dell said then that the Windows "
                          "11 version would follow in early 2026. The card "
                          "takes the place of a discrete GPU — the machine is "
                          "ordered with one or the other."
                    ),
                    novice=(
                        "This is the machine the twin models. It is the first "
                        "laptop of its class sold with a discrete NPU for "
                        "business use. An NPU, or neural processing unit, is a "
                        "chip made for running AI models. Discrete means it is "
                        "a separate card with memory of its own, where most "
                        "laptops have only a small NPU inside the main "
                        "processor that shares the laptop's memory. In every "
                        "other way this is a full professional laptop, so it "
                        "can be someone's main computer and also run a very "
                        "large AI model with no connection to anything. Dell "
                        "showed it in May 2025 and began selling it in "
                        "November 2025 with the Ubuntu operating system, "
                        "saying that Windows would follow. The card goes where "
                        "a separate graphics card would go, so a buyer gets "
                        "one or the other."
                    ),
                    expert=(
                        "The first mobile workstation with an enterprise "
                        "discrete NPU: a dedicated inference card with its own "
                        "memory. Shown at Dell Technologies World, May 2025; "
                        "shipped 20 November 2025 on Ubuntu 24.04 LTS, Windows "
                        "11 promised for early 2026. The card replaces the "
                        "discrete GPU: one or the other."
                    ),
                ),
            ),
            CatalogOption(
                id="promax18plus",
                name="Dell Pro Max 18 Plus",
                summary=(
                    "The 18-inch sibling. Reported at announcement as a "
                    "second home for the card; not a documented option."
                ),
                details=L(
                    standard=(
                        "PCMag reported in May 2025 that the 18-inch Pro Max "
                        "Plus would also be offered with the Qualcomm card. "
                        "Dell's own product brief and shipping announcement "
                        "name only the 16 Plus, so treat this entry as a "
                        "reported option rather than a confirmed one. The "
                        "reasoning is what matters. "
                        "For inference the extra size buys exactly one thing, "
                        "and it is the right one: the ability to hold a given "
                        "wattage for longer without the fans becoming the "
                        "limiting factor. If the workload is a handful of short "
                        "prompts a day the difference is invisible; if it is an "
                        "agent grinding through documents for an hour, it is "
                        "the whole difference."
                    ),
                    novice=(
                        "A magazine, PCMag, reported in May 2025 that the "
                        "larger 18-inch laptop would also be sold with this "
                        "card. Dell's own documents mention only the 16-inch "
                        "one, so take this entry as something reported and not "
                        "confirmed. The reasoning is still useful. For running "
                        "AI models, a bigger body gives one advantage: it can "
                        "keep up a given level of power for longer before heat "
                        "becomes the limit. Someone who asks a few short "
                        "questions a day will never notice. Someone whose AI "
                        "assistant works through documents for an hour will "
                        "find it makes all the difference."
                    ),
                    expert=(
                        "Reported by PCMag (May 2025), not named in Dell's "
                        "brief or shipping announcement: treat as unconfirmed. "
                        "For inference the larger chassis buys one thing, a "
                        "held wattage for longer. Invisible for short prompts, "
                        "decisive for hour-long agent runs."
                    ),
                ),
            ),
            CatalogOption(
                id="promax16",
                name="Dell Pro Max 16 (no discrete NPU)",
                summary=(
                    "The conventional configuration — integrated NPU and an "
                    "optional workstation GPU."
                ),
                details=L(
                    standard=(
                        "Worth listing because it is the honest baseline. This "
                        "machine still has an integrated NPU in its processor "
                        "(Intel rates the Core Ultra 200HX's at 13 TOPS) and "
                        "can carry a workstation GPU with up to 24 GB of its "
                        "own memory. It will run small models comfortably. What it "
                        "cannot do is hold a hundred-billion-parameter model "
                        "resident: the integrated NPU draws on system memory "
                        "shared with everything else, and 24 GB of graphics "
                        "memory is well short of 61 GB. The gap is "
                        "not about speed; it is about capacity."
                    ),
                    novice=(
                        "The ordinary version, listed so there is something "
                        "fair to compare against. Its main processor still "
                        "contains a small NPU, and it can have a professional "
                        "graphics card with up to 24 GB of memory. It runs "
                        "small AI models comfortably. It cannot keep a very "
                        "large model loaded. The small NPU has to use the "
                        "laptop's ordinary memory, which everything else is "
                        "using too, and 24 GB on a graphics card is far short "
                        "of the roughly 61 GB the large model needs. The "
                        "difference between the two machines is about how much "
                        "fits. It is not about speed."
                    ),
                    expert=(
                        "The baseline: integrated NPU (13 TOPS per Intel, Core "
                        "Ultra 200HX) and an optional workstation GPU with up "
                        "to 24 GB. Small models run well. A 100B-class model "
                        "cannot stay resident: shared system memory on one "
                        "side, 24 GB against 61 GB on the other. A capacity "
                        "gap, not a speed gap."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="npu",
        name="Discrete NPU card",
        blurb=L(
            standard=(
                "The accelerator and, more importantly, the memory it brings "
                "with it — the single decision that sets which models will run."
            ),
            novice=(
                "The AI card and, more important, the memory that comes on it. "
                "A model has to fit in that memory to run at all, so this one "
                "choice decides which models the laptop can use."
            ),
            expert=(
                "The accelerator and its memory. The memory sets which models "
                "run."
            ),
        ),
        limits="2 × AI-100, 32 AI cores, 64 GB dedicated AI memory (2 × 32 GB)",
        region_ids=["npu-1", "npu-2", "aimem"],
        options=[
            CatalogOption(
                id="ai100-dual",
                name="Qualcomm AI 100 PC Inference Card — dual NPU, 64 GB",
                summary=(
                    "Two AI-100 NPUs, 32 AI cores, ~450 TOPS, and 64 GB of "
                    "dedicated AI memory."
                ),
                details=L(
                    standard=(
                        "The configuration in this twin, and the only one Dell "
                        "lists. Two inference processors, each with 16 AI "
                        "cores and its own 32 GB bank of LPDDR4x, on one "
                        "module in the slot a discrete GPU would otherwise "
                        "occupy; the 64 GB belongs to the card and to nothing "
                        "else, and a large model is split across both banks. "
                        "TOPS ("
                        + term("TOPS", "trillions of operations per second")
                        + ") is the headline number, widely reported as "
                            "roughly 450 for 8-bit arithmetic within a 75 W "
                            "envelope, but the 64 GB is the number that "
                            "decides what is possible. Dell's figure for the "
                            "ceiling is about 120 billion parameters with "
                            "four-bit (MXINT4) weights. This twin's estimate "
                            "of 4.5 bits a weight does not reproduce it: 120B "
                            "would take 67.5 GB, and even 4.25 bits leaves "
                            "under the 0.5 GB runtime reserve. A "
                            "109-billion-parameter model fits in roughly 61 GB "
                            "(illustrative), leaving a little room for the KV "
                            "cache — "
                            + "the running record of the conversation, which grows with context length"
                            + ". Compute runs at FP16 (16-bit floating point) "
                              "even though the weights are stored compressed; "
                              "those are separate decisions and only the "
                              "storage one makes the model fit."
                    ),
                    novice=(
                        "This is the card in the twin, and the only version "
                        "Dell lists. It carries two AI processors on one "
                        "module, and each has 32 GB of memory of its own. The "
                        "64 GB in total belongs to the card and to nothing "
                        "else in the laptop, and a large model is spread "
                        "across both halves. The number usually advertised for "
                        "a card like this is its speed, measured in TOPS, "
                        "trillions of operations a second. The number that "
                        "really decides what is possible is the 64 GB. An AI "
                        "model is a huge list of numbers called weights, and "
                        "they can be stored in a compressed form of about four "
                        "bits each. Stored that way, a model with 109 billion "
                        "weights takes about 61 GB by this twin's estimate, "
                        "which is 4.5 bits a weight. "
                        "That leaves a little room for the record of the "
                        "conversation so far, which grows as the conversation "
                        "gets longer. The card still does its calculations at "
                        "higher precision than the compressed storage. Only "
                        "the storage choice is what makes the model fit."
                    ),
                    expert=(
                        "2 x AI-100, 16 AI cores and 32 GB LPDDR4x each, in "
                        "the discrete GPU's slot; a large model spans both "
                        "banks. About 450 TOPS (8-bit) in a 75 W envelope, as "
                        "widely reported. Dell's ceiling: about 120B "
                        "parameters at MXINT4; at this twin's 4.5 bits that is "
                        "67.5 GB, and at 4.25 bits it is inside the 0.5 GB "
                        "reserve. 109B fits in roughly 61 GB "
                        "(illustrative), leaving room for KV cache. Compute is "
                        "FP16; only the storage format makes the model fit."
                    ),
                ),
            ),
            CatalogOption(
                id="ai100-single",
                name="One NPU, one 32 GB bank",
                summary=(
                    "A way of using the card, not a separate part: a model "
                    "that fits in one NPU's 32 GB."
                ),
                details=L(
                    standard=(
                        "Dell sells the card in one form, with both NPUs. But "
                        "the host sees two devices, each with its own 32 GB, "
                        "so a model that fits in one bank runs on one NPU and "
                        "leaves the other free. Half the card, and therefore "
                        "half the ceiling. This is "
                        "the right plan when the target models are in the 7 "
                        "to 30 billion parameter range, which covers most "
                        "coding assistants, summarizers, and domain-tuned "
                        "models in practice. The reasoning to apply is "
                        "unglamorous: work out the resident size of the largest "
                        "model you actually intend to run, add the KV cache for "
                        "your longest realistic context, and check it against "
                        "32 GB and 64 GB. Nothing else about the card matters "
                        "as much."
                    ),
                    novice=(
                        "This is not a different card. Dell sells one version, "
                        "with both AI processors. The laptop sees them as two "
                        "separate devices with 32 GB each. A model small "
                        "enough to fit in one half runs on one processor and "
                        "leaves the other free. That is the right plan for "
                        "small and medium models, which is most coding "
                        "helpers, summarisers and models tuned for one "
                        "subject. The way to decide is plain. Find the size in "
                        "memory of the largest model you really mean to run. "
                        "Add the room needed to remember your longest "
                        "conversation or document. Then compare the total with "
                        "32 GB and with 64 GB. Nothing else about the card "
                        "matters as much."
                    ),
                    expert=(
                        "A usage mode, not a part: the host sees two devices "
                        "of 32 GB, so a model that fits one bank leaves the "
                        "other NPU free. Right for 7B to 30B models. Method: "
                        "resident size of the largest intended model plus KV "
                        "cache at the longest realistic context, checked "
                        "against 32 and 64 GB."
                    ),
                ),
            ),
            CatalogOption(
                id="integrated-only",
                name="Integrated NPU only",
                summary=(
                    "The NPU already inside the host processor — no card, "
                    "no dedicated memory."
                ),
                details=L(
                    standard=(
                        "Every current business laptop processor includes a "
                        "modest NPU — 13 TOPS by Intel's rating in this "
                        "machine's Core Ultra 200HX, 40 to 50 in thin-and-light "
                        "Copilot+ parts — and it is "
                        "genuinely useful: background blur, live captioning, "
                        "local transcription, small classifiers running "
                        "continuously at very low power. It shares system "
                        "memory with the operating system, so a large model "
                        "would contend with everything else on the machine and "
                        "hit a ceiling set by however much DRAM was ordered. "
                        "The two accelerators are complements, not rivals — the "
                        "integrated one for always-on background work, the "
                        "discrete one for the model you sat down to use."
                    ),
                    novice=(
                        "Every current business laptop already has a small NPU "
                        "inside its main processor. It is useful for light "
                        "jobs that run all the time on very little power: "
                        "blurring the background on a video call, live "
                        "captions, turning speech into text. It has no memory "
                        "of its own. It uses the laptop's ordinary memory "
                        "along with the operating system and every open "
                        "program. A large model there would compete with "
                        "everything else, and could never be bigger than the "
                        "memory the laptop was bought with. The small NPU and "
                        "the separate card do not compete. One is for constant "
                        "background work, and the other is for the model you "
                        "sat down to use."
                    ),
                    expert=(
                        "13 TOPS in this machine's Core Ultra 200HX (Intel); "
                        "40 to 50 in thin-and-light Copilot+ parts. Good for "
                        "always-on, low-power work. Shares system DRAM, so a "
                        "large model contends with the OS and is capped by "
                        "installed memory. A complement to the card, not a "
                        "rival."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host-cpu",
        name="Host processor",
        blurb=L(
            standard=(
                "Runs the workstation and orchestrates the card — then, during "
                "generation, does almost nothing."
            ),
            novice=(
                "The laptop's main processor. It runs the computer and tells "
                "the AI card what to do. While the card is producing an "
                "answer, the processor has almost nothing to do."
            ),
            expert=(
                "Runs the workstation and orchestrates the card. Nearly idle "
                "during generation."
            ),
        ),
        limits="Mobile workstation-class processors with an integrated NPU",
        region_ids=["cpu"],
        options=[
            CatalogOption(
                id="cpu-balanced",
                name="Balanced workstation processor",
                summary=(
                    "Enough cores for the workstation's day job; inference "
                    "does not need more."
                ),
                details=L(
                    standard=(
                        "During generation the CPU tokenizes input, "
                        "detokenizes output, and waits. That is the entire "
                        "contribution, because the forward pass happens on the "
                        "other side of the PCIe boundary. So the processor "
                        "should be sized for whatever else the machine does — "
                        "compiling, CAD, simulation, a browser with too many "
                        "tabs — and not for the model. The pleasant consequence "
                        "is that the workstation stays fully responsive while a "
                        "very large model is running, which is emphatically not "
                        "true when inference borrows the GPU."
                    ),
                    novice=(
                        "While the card writes an answer, the main processor "
                        "does two small things. It turns your typed words into "
                        "the numbered pieces a model works with, called "
                        "tokens, and it turns the model's tokens back into "
                        "words. The real calculation happens on the card. So "
                        "choose the processor for whatever else the laptop "
                        "does, such as building software or design work, and "
                        "not for the AI model. A pleasant result is that the "
                        "laptop stays quick and responsive while a very large "
                        "model runs. That is not so when the model has to "
                        "borrow the graphics card."
                    ),
                    expert=(
                        "During generation the CPU tokenizes, detokenizes and "
                        "waits: the forward pass is across the PCIe boundary. "
                        "Size it for the other work. The workstation stays "
                        "responsive, unlike inference on the GPU."
                    ),
                ),
            ),
            CatalogOption(
                id="cpu-top",
                name="Top-bin workstation processor",
                summary=(
                    "For machines whose non-AI workload is the demanding "
                    "part."
                ),
                details=L(
                    standard=(
                        "Choose this on the merits of the other work. A faster "
                        "host will shave a little off model load time, since "
                        "reading 61 GB off the SSD and pushing it across PCIe "
                        "is partly a host-driven operation, but that cost is "
                        "paid once per model rather than per prompt. It will "
                        "not make a single token arrive faster."
                    ),
                    novice=(
                        "Pick this only if the laptop's other work needs it. A "
                        "faster processor makes loading a model a little "
                        "quicker, because reading tens of gigabytes from the "
                        "drive and sending them to the card is partly the "
                        "processor's job. That time is spent once for each "
                        "model, and not once for each question. It will not "
                        "make the answer appear any faster."
                    ),
                    expert=(
                        "Choose on the other workload. Slightly faster model "
                        "load (61 GB off SSD and across PCIe is partly "
                        "host-driven), paid once per model. No effect on token "
                        "rate."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="sysmem",
        name="System memory",
        blurb=L(
            standard=(
                "Host DRAM — for the operating system and applications, not for "
                "the model."
            ),
            novice=(
                "The laptop's ordinary memory. It is for the operating system "
                "and the programs you run. The AI model does not live in it."
            ),
            expert=(
                "Host DRAM: for the OS and applications, not the model."
            ),
        ),
        limits="DDR5 on a CAMM2 module, on the host side of the PCIe boundary",
        region_ids=["dram"],
        options=[
            CatalogOption(
                id="mem-32",
                name="32 GB",
                summary="Adequate, because the model is not living here.",
                details=L(
                    standard=(
                        "This is the configuration decision that changes most "
                        "when a discrete NPU is present. On a machine without "
                        "one, system memory is the model's ceiling, and buyers "
                        "over-specify it for exactly that reason. With 64 GB on "
                        "the card, host memory returns to being sized for "
                        "ordinary work. The model never touches it after load."
                    ),
                    novice=(
                        "This is the buying decision that changes most when "
                        "the laptop has the separate AI card. On a laptop "
                        "without one, the model has to fit in the ordinary "
                        "memory, and people buy far more memory than they "
                        "otherwise would for that reason alone. With 64 GB on "
                        "the card, the ordinary memory can go back to being "
                        "sized for ordinary work. Once the model has been "
                        "loaded onto the card, it never uses the laptop's own "
                        "memory again."
                    ),
                    expert=(
                        "With 64 GB on the card, host memory is sized for "
                        "ordinary work again. The model never touches it after "
                        "load."
                    ),
                ),
            ),
            CatalogOption(
                id="mem-64",
                name="64 GB or more",
                summary=(
                    "For workstation workloads that genuinely need it, "
                    "alongside inference."
                ),
                details=(
                    "Worth buying for simulation, large datasets, virtual "
                    "machines, or heavy container work — the things a "
                    "workstation was always bought for. It will not raise "
                    "the size of the model you can run, since that is set "
                    "entirely by the card's own pool."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage — the model library",
        blurb=L(
            standard=(
                "Where compiled models sit between runs, and the only stage "
                "where their size costs time."
            ),
            novice=(
                "The drive where AI models are kept when they are not running. "
                "It is the only place where a model's size costs you time, and "
                "only while the model is being loaded."
            ),
            expert=(
                "Where compiled models rest. The only stage where size costs "
                "time."
            ),
        ),
        limits="NVMe SSD; a 109B model occupies roughly 61 GB at rest",
        region_ids=["ssd"],
        options=[
            CatalogOption(
                id="ssd-2tb",
                name="2 TB NVMe",
                summary="Room for a working set of several large models.",
                details=L(
                    standard=(
                        "A compiled container for a large model runs to tens of "
                        "gigabytes, so a model library is a real storage "
                        "consideration in a way that ordinary applications are "
                        "not. Read speed matters for exactly one operation — "
                        "load — and load happens once per model, not per "
                        "prompt. Switching between two already-compiled models "
                        "is a load, not a recompile, so keeping several on disk "
                        "is the normal working pattern."
                    ),
                    novice=(
                        "A large AI model, prepared for this card, is a single "
                        "file of tens of gigabytes. A collection of models "
                        "therefore takes up real space on the drive, in a way "
                        "ordinary programs do not. The drive's speed matters "
                        "for one thing only, loading a model, and that happens "
                        "once per model and not once per question. Changing "
                        "from one prepared model to another is just a load. "
                        "Nothing has to be prepared again. Keeping several on "
                        "the drive is the normal way to work."
                    ),
                    expert=(
                        "A compiled container is tens of gigabytes. Read speed "
                        "matters only at load, once per model. Switching "
                        "compiled models is a load, not a recompile."
                    ),
                ),
            ),
            CatalogOption(
                id="ssd-4tb",
                name="4 TB NVMe or dual drives",
                summary=(
                    "For teams keeping many model variants, or model files "
                    "alongside large datasets."
                ),
                details=(
                    "Fine-tuned variants multiply quickly: one base model "
                    "plus a handful of domain adaptations is already "
                    "several hundred gigabytes. A second drive also lets "
                    "the model library live separately from the operating "
                    "system, which makes re-imaging a machine considerably "
                    "less painful."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="accelerators",
        name="Other accelerators on board",
        blurb=L(
            standard=(
                "What else in the machine can run a model, and why it is not "
                "the same thing."
            ),
            novice=(
                "The other parts of the laptop that are able to run an AI "
                "model, and why they are not the same thing as the card."
            ),
            expert=(
                "What else on board can run a model, and how it differs."
            ),
        ),
        limits="Integrated NPU 13 TOPS (Intel); workstation GPU only instead of the card",
        region_ids=["cpu", "pcie"],
        options=[
            CatalogOption(
                id="igpu-npu",
                name="Integrated NPU — always-on background work",
                summary=(
                    "Low power, always available, sharing system memory."
                ),
                details=(
                    "The processor's own NPU is the right home for small "
                    "models that run continuously and must cost almost "
                    "nothing: noise suppression, background blur, "
                    "transcription, on-device search indexing. It is not "
                    "competing with the card, and treating it as a smaller "
                    "version of the card is the wrong mental model — the "
                    "difference is that it has no memory of its own."
                ),
            ),
            CatalogOption(
                id="rtx-gpu",
                name="Workstation GPU (instead of the card)",
                summary=(
                    "Excellent at training, rendering, and bursty compute; "
                    "an awkward fit for sustained inference."
                ),
                details=L(
                    standard=(
                        "This is an either/or choice: the inference card takes "
                        "the discrete GPU's place, so a Pro Max 16 Plus has one "
                        "or the other. "
                        "A mobile workstation GPU has more raw floating-point "
                        "throughput than the inference card and is the right "
                        "tool for rendering, simulation, and fine-tuning a "
                        "small model locally. For serving a large model it runs "
                        "into two problems: its memory tops out at 24 GB on "
                        "this chassis and is shared with graphics, and its power and "
                        "thermal design assumes bursts, so a long generation "
                        "hits a high rate and then throttles. Sustained token "
                        "rate, not peak, is what an interactive assistant is "
                        "judged on."
                    ),
                    novice=(
                        "This is a choice between two things. The AI card goes "
                        "in the place of the separate graphics card, so a "
                        "laptop has one or the other. A professional graphics "
                        "card is faster at raw calculation, and it is the "
                        "right tool for drawing 3D images, for simulation and "
                        "for adjusting a small model on the laptop. For "
                        "running a large model it has two problems. Its memory "
                        "stops at 24 GB in this laptop and is shared with the "
                        "screen's graphics. And it is built to work in short "
                        "bursts, so in a long answer it starts fast and then "
                        "slows down as it heats up. An AI assistant is judged "
                        "on the speed it can keep up, not on its best moment."
                    ),
                    expert=(
                        "Either/or with the card. More raw floating-point "
                        "throughput: right for rendering, simulation, local "
                        "fine-tuning. For serving a large model: 24 GB shared "
                        "with graphics, and a burst-oriented power and thermal "
                        "design that throttles on long generations. Sustained "
                        "token rate is the measure."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="toolchain",
        name="Model toolchain",
        blurb=L(
            standard=(
                "How a trained model becomes something this specific silicon "
                "can execute."
            ),
            novice=(
                "The software steps that turn a finished AI model into a form "
                "this particular card can run."
            ),
            expert=(
                "From trained model to something this silicon executes."
            ),
        ),
        limits="Ahead-of-time compilation; ONNX in, hardware container out",
        region_ids=["runtime"],
        options=[
            CatalogOption(
                id="onnx-compile",
                name="ONNX export and ahead-of-time compilation",
                summary=(
                    "Export to an open interchange format, then compile "
                    "once for the card."
                ),
                details=L(
                    standard=(
                        "The standard path. A trained model is exported to "
                        "ONNX — "
                        + term("ONNX", "an open format for describing neural networks")
                        + " — and compiled into a container built for this "
                          "hardware: the graph partitioned across the card's "
                          "32 AI cores, quantization chosen per tensor, "
                          "execution schedule fixed. Compilation is slow and "
                          "happens on a build machine, and that is precisely "
                          "why runtime behaviour is so steady. Nothing is "
                          "being decided dynamically while tokens are being "
                          "produced."
                    ),
                    novice=(
                        "The usual route has two steps. First the model is "
                        "saved in ONNX, an open file format for describing AI "
                        "models that many tools understand. Then it is "
                        "compiled, which means translated ahead of time into a "
                        "package made for this exact card. The translation "
                        "decides which of the card's 32 AI cores does which "
                        "part of the work, how each part of the model is "
                        "compressed, and the order everything runs in. It is "
                        "slow, and it is done on another computer. That is the "
                        "reason the card behaves so steadily afterwards. "
                        "Nothing is left to decide while the answer is being "
                        "written."
                    ),
                    expert=(
                        "Export to ONNX, then compile ahead of time into a "
                        "hardware container: graph partitioned across 32 AI "
                        "cores, per-tensor quantization, fixed schedule. Slow, "
                        "on a build machine, and the reason runtime is steady."
                    ),
                ),
            ),
            CatalogOption(
                id="quantization",
                name="Quantization strategy",
                summary=(
                    "How aggressively weights are compressed — the lever "
                    "that decides whether a model fits."
                ),
                details=L(
                    standard=(
                        "Quantization stores each weight in fewer bits than the "
                        "16 or 32 it was trained with. Four-bit weights — "
                        "MXINT4, the format Dell's brief names — are "
                        "what let 109 billion parameters occupy about 61 GB "
                        "rather than 218 GB. That is this twin's estimate, "
                        "about 4.5 bits a weight once scales and higher-"
                        "precision parts are counted; at that rate Dell's "
                        "120-billion-parameter ceiling would need 67.5 GB, "
                        "before the 0.5 GB runtime reserve, and does not fit. "
                        "Qualcomm's own published model "
                        "builds mostly use six-bit MXFP6, which is gentler on "
                        "accuracy and would not fit a model this large. "
                        "The cost is a small, measurable "
                        "loss of accuracy that varies by model and by task, so "
                        "the honest engineering step is to evaluate the "
                        "quantized model on your own task rather than trusting "
                        "a benchmark. Note that compressing storage is separate "
                        "from computing at reduced precision: this card does "
                        "the arithmetic at FP16 regardless."
                    ),
                    novice=(
                        "A model is a huge list of numbers called weights. "
                        "Quantization stores each weight in fewer bits than it "
                        "was trained with, which is like rounding it. With "
                        "about four bits for each weight, a model of 109 "
                        "billion weights takes about 61 GB. Without the "
                        "rounding it would take 218 GB. Dell's stated limit "
                        "for the card is about 120 billion weights. This "
                        "twin's 4.5 bits a weight would put that at 67.5 GB, "
                        "more than the card has, before the half a gigabyte "
                        "the software needs. Qualcomm, which makes the card, mostly "
                        "publishes models with a gentler six-bit rounding. "
                        "That keeps more accuracy, and a model this large "
                        "would not fit that way. The rounding costs a small "
                        "amount of accuracy, and the amount differs between "
                        "models and between tasks. The honest thing to do is "
                        "to test the rounded model on your own work and not "
                        "rely on a published score."
                    ),
                    expert=(
                        "Fewer bits per weight than the 16 or 32 of training. "
                        "MXINT4 puts 109B parameters in about 61 GB (4.5 "
                        "bits assumed) against 218 GB; Dell's 120B would be "
                        "67.5 GB, over the card before the 0.5 GB reserve. "
                        "Qualcomm's published builds mostly use MXFP6, which "
                        "would not fit this size. Accuracy cost varies by "
                        "model and task: evaluate on your own. Compute stays "
                        "FP16."
                    ),
                ),
            ),
            CatalogOption(
                id="ai-studio",
                name="Dell Pro AI Studio",
                summary=(
                    "Dell's tooling for packaging and deploying models to a "
                    "fleet of AI PCs."
                ),
                details=L(
                    standard=(
                        "Compiling a model once is a development task; getting "
                        "the same validated model onto four hundred laptops is "
                        "an IT task, and a different one. Dell's AI PC "
                        "enablement tooling covers the second: packaging "
                        "models, targeting the right accelerator on each "
                        "machine, and versioning what is deployed. This is the "
                        "unglamorous half of on-device AI and usually the half "
                        "that decides whether a pilot becomes a rollout."
                    ),
                    novice=(
                        "Preparing a model once is a job for a developer. "
                        "Getting the same tested model onto four hundred "
                        "laptops is a job for an IT department, and it is a "
                        "different job. Dell's tools cover the second one. "
                        "They package models, send each laptop the version "
                        "that suits its hardware, and keep track of which "
                        "version is installed where. This is the less exciting "
                        "half of running AI on laptops. It is usually the half "
                        "that decides whether a trial turns into something the "
                        "whole company uses."
                    ),
                    expert=(
                        "Dell's AI PC tooling for the fleet half: packaging "
                        "models, targeting each machine's accelerator, "
                        "versioning deployments. Usually what decides whether "
                        "a pilot becomes a rollout."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="models",
        name="Models that fit",
        blurb=L(
            standard=(
                "What 64 GB of dedicated memory actually buys, in models you "
                "would want to run."
            ),
            novice=(
                "What 64 GB of memory on the card lets you do, described as "
                "the kinds of AI model you might really want to run."
            ),
            expert=(
                "What 64 GB of dedicated memory buys, in models."
            ),
        ),
        limits="Dell: up to ~120 billion parameters with MXINT4. Twin: about 110 billion at 4.5 bits, 0.5 GB reserve and an 8,192-token cache",
        region_ids=["aimem"],
        options=[
            CatalogOption(
                id="large-moe",
                name="Large mixture-of-experts model (~109B parameters)",
                summary=(
                    "The demonstrated case — a frontier-class open model "
                    "running with no network."
                ),
                details=L(
                    standard=(
                        "Dell demonstrated a 109-billion-parameter Llama 4 "
                        "Scout model generating text on this machine offline, "
                        "at Dell Technologies World in May 2025. Models "
                        "of this size are typically mixture-of-experts designs: "
                        "all the parameters must be held in memory, but only a "
                        "fraction of them are used for any given token, so the "
                        "arithmetic per token is far lower than the parameter "
                        "count suggests. That architecture is unusually kind to "
                        "this hardware, because it trades exactly what the card "
                        "has plenty of — memory capacity — against what it has "
                        "less of than a datacenter GPU, which is bandwidth."
                    ),
                    novice=(
                        "Dell showed a model with 109 billion weights, Llama 4 "
                        "Scout, writing text on this laptop with no network "
                        "connection, in May 2025. Models this large are "
                        "usually built as a mixture of experts. The whole "
                        "model has to be held in memory, but only a part of it "
                        "is used for each word it writes. So the work per word "
                        "is much less than the model's size suggests. That "
                        "design suits this card well. The card has plenty of "
                        "room to hold a model. What it has less of than a "
                        "data-centre graphics card is the speed at which it "
                        "can read its memory. A mixture-of-experts model needs "
                        "a lot of the first and less of the second."
                    ),
                    expert=(
                        "Dell demonstrated Llama 4 Scout (109B) generating "
                        "offline at Dell Technologies World, May 2025. "
                        "Mixture-of-experts: all parameters resident, a "
                        "fraction active per token. It spends capacity, which "
                        "the card has, and spares bandwidth, which it has less "
                        "of than a datacenter GPU."
                    ),
                ),
            ),
            CatalogOption(
                id="dense-mid",
                name="Dense mid-size model (7B–70B)",
                summary=(
                    "The everyday case: fast, comfortable, plenty of "
                    "headroom for long context."
                ),
                details=L(
                    standard=(
                        "A dense model uses every parameter for every token, so "
                        "the token rate is set fairly directly by how fast the "
                        "weights can be read from on-card memory. At these "
                        "sizes there is generous room left for the KV cache, "
                        "which means long documents and long conversations "
                        "without the context window becoming the binding "
                        "constraint — often the more practical limitation in "
                        "real work than model quality."
                    ),
                    novice=(
                        "A dense model uses every one of its weights for every "
                        "word it writes. Its speed therefore depends quite "
                        "directly on how quickly the card can read the weights "
                        "from its memory. A medium-sized model leaves a lot of "
                        "the card's memory free. That free space holds the "
                        "record of the conversation or document so far. Long "
                        "documents and long conversations then work without "
                        "running out of room, which in real work is often a "
                        "tighter limit than how clever the model is."
                    ),
                    expert=(
                        "Every parameter per token, so token rate tracks "
                        "on-card memory read speed. Generous KV cache room at "
                        "these sizes: long context stops being the binding "
                        "constraint."
                    ),
                ),
            ),
            CatalogOption(
                id="multi-model",
                name="Several models resident at once",
                summary=(
                    "Split the pool: a generalist plus specialists, no "
                    "reload between them."
                ),
                details=L(
                    standard=(
                        "Sixty-four gigabytes, in two 32 GB banks, can hold one "
                        "very large model split across both or several smaller "
                        "ones placed on one NPU or the other — a mid-size "
                        "general model, an embedding model for retrieval, and a "
                        "small fast model for classification and routing. For "
                        "agent workloads that switch between roles constantly, "
                        "this is usually worth more than one larger model, "
                        "because switching costs nothing when both are already "
                        "resident."
                    ),
                    novice=(
                        "The card's 64 GB comes as two halves of 32 GB. It can "
                        "hold one very large model spread over both halves, or "
                        "several smaller models at once: say a general model, "
                        "a model that helps find relevant documents, and a "
                        "small quick model that sorts requests. An AI agent, "
                        "which is a program that works through a task in "
                        "steps, keeps changing between jobs like these. When "
                        "every model it needs is already loaded, changing "
                        "between them takes no time. For that kind of work "
                        "this is usually worth more than one bigger model."
                    ),
                    expert=(
                        "2 x 32 GB holds one large model across both banks or "
                        "several smaller ones, for example a generalist, an "
                        "embedding model and a small router. For agents, "
                        "zero-cost switching between resident models usually "
                        "beats one larger model."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="thermal-power",
        name="Thermal and power",
        blurb=L(
            standard=(
                "What decides the token rate you can hold for an hour, as "
                "opposed to for thirty seconds."
            ),
            novice=(
                "The things that decide how fast the card can work for a whole "
                "hour, which is a different question from how fast it can work "
                "for thirty seconds."
            ),
            expert=(
                "What sets the token rate held for an hour, not for thirty "
                "seconds."
            ),
        ),
        limits="Vapor chamber cooling; card envelope 75 W (reported); rail shared with the CPU",
        region_ids=["thermal", "power"],
        options=[
            CatalogOption(
                id="sustained-cooling",
                name="Sustained-load cooling",
                summary=(
                    "Designed for a flat duty cycle rather than bursts."
                ),
                details=L(
                    standard=(
                        "Inference is an unusual laptop workload: constant, "
                        "moderate, and long. That is easier to cool than a "
                        "gaming spike, but only if the design expects it. The "
                        "measurement worth watching is not a peak figure but "
                        "the absence of decline — a wattage that holds for the "
                        "length of a generation. This repo's IR7000 twin is the "
                        "same argument at 264 kW, where sustained AI load is "
                        "what forces liquid cooling on an entire rack."
                    ),
                    novice=(
                        "Running an AI model is an unusual kind of work for a "
                        "laptop. It is steady, moderate and long. That is "
                        "easier to cool than the sudden peaks of a video game, "
                        "but only when the laptop was designed with it in "
                        "mind. The thing to watch is not the highest number "
                        "reached. It is whether the power stays level for the "
                        "whole time an answer is being written. The IR7000 "
                        "twin in this project makes the same argument at 264 "
                        "kilowatts, where steady AI work is the reason a whole "
                        "rack of servers has to be cooled with liquid."
                    ),
                    expert=(
                        "A flat, moderate, long duty cycle. The measure is the "
                        "absence of decline: wattage that holds for the "
                        "generation. The IR7000 twin is the same argument at "
                        "264 kW."
                    ),
                ),
            ),
            CatalogOption(
                id="adapter",
                name="Adapter and battery operation",
                summary=(
                    "Assumed here: the card runs on battery too, at a "
                    "lower sustained wattage."
                ),
                details=L(
                    standard=(
                        "The power path here is the one this repo's Alienware "
                        "twin models in detail: an adapter negotiating its "
                        "capability with the embedded controller, a system "
                        "budget divided between the CPU and the inference "
                        "card, and a battery able to supplement the "
                        "adapter under peak demand. The card's reported 75 W "
                        "envelope is modest by accelerator standards, which is "
                        "what makes it viable in a laptop. Dell does not "
                        "document battery behaviour; this twin assumes the "
                        "model still runs, at a lower held wattage and a "
                        "correspondingly lower token rate."
                    ),
                    novice=(
                        "This is the power arrangement that the Alienware twin "
                        "in this project shows in detail. The charger tells "
                        "the laptop how much power it can give. That power is "
                        "shared between the main processor and the AI card. "
                        "The battery can add to the charger when demand peaks. "
                        "The card is reported to use up to 75 watts, which is "
                        "modest for an AI accelerator and is what makes it "
                        "workable in a laptop. Dell does not document what "
                        "happens on battery alone. This twin assumes the model "
                        "still runs, with less power and so more slowly."
                    ),
                    expert=(
                        "The Alienware twin's power path: adapter negotiation "
                        "with the EC, a budget split between CPU and card, "
                        "battery supplement at peak. Reported 75 W card "
                        "envelope. Battery behaviour is undocumented by Dell; "
                        "assumed here to run at a lower held wattage and token "
                        "rate."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Deployment, security, and support",
        blurb=L(
            standard=(
                "Turning one impressive laptop into a fleet an IT organization "
                "will actually approve."
            ),
            novice=(
                "What it takes to go from one impressive laptop to hundreds of "
                "them that a company's IT department is willing to approve and "
                "look after."
            ),
            expert=(
                "From one laptop to a fleet IT will approve."
            ),
        ),
        limits="Commercial-grade manageability and support programs",
        region_ids=[],
        options=[
            CatalogOption(
                id="data-residency",
                name="Data residency by construction",
                summary=(
                    "The strongest security property here is architectural, "
                    "not a feature."
                ),
                details=L(
                    standard=(
                        "Nothing leaves the machine because nothing needs to. "
                        "There is no prompt in a hosted log, no retention "
                        "policy to negotiate, and no vendor to trust with the "
                        "contents of a document. For regulated work this "
                        "reframes the approval conversation entirely: the "
                        "question stops being 'what does the provider do with "
                        "our data' and becomes the ordinary endpoint-security "
                        "question the organization already knows how to answer."
                    ),
                    novice=(
                        "Nothing leaves the laptop, because nothing needs to. "
                        "Your question is not written into a record on some "
                        "company's servers. There is no agreement to negotiate "
                        "about how long your data is kept, and no outside "
                        "company that has to be trusted with a document's "
                        "contents. For work governed by strict rules this "
                        "changes the discussion about whether the tool may be "
                        "used. The question is no longer what an outside "
                        "provider does with the data. It is the ordinary "
                        "question of how well the laptop itself is protected, "
                        "which the organisation already knows how to answer."
                    ),
                    expert=(
                        "Nothing leaves because nothing needs to: no hosted "
                        "log, no retention terms, no vendor trust. Approval "
                        "becomes the ordinary endpoint-security question."
                    ),
                ),
            ),
            CatalogOption(
                id="fleet",
                name="Fleet management and model versioning",
                summary=(
                    "Knowing which model version is on which machine, and "
                    "being able to change it."
                ),
                details=L(
                    standard=(
                        "An on-device model is a deployed artifact like any "
                        "other, with the awkward property that it is large and "
                        "changes meaning subtly between versions. Fleet tooling "
                        "has to answer which build is where, push a replacement "
                        "without a sixty-gigabyte download over a hotel "
                        "connection, and roll back when a new version behaves "
                        "worse on the task that matters. This repo's CloudIQ "
                        "twin covers the same discipline for infrastructure."
                    ),
                    novice=(
                        "A model installed on a laptop is a piece of software "
                        "to be managed like any other. It has two awkward "
                        "features. It is very large, and a new version can "
                        "behave a little differently in ways that are hard to "
                        "see. The tools that manage a company's laptops have "
                        "to know which version is on which machine. They have "
                        "to replace it without making someone download sixty "
                        "gigabytes over a hotel's internet connection. And "
                        "they have to put the old version back if the new one "
                        "does worse on the task that matters. The CloudIQ twin "
                        "in this project covers the same discipline for "
                        "data-centre equipment."
                    ),
                    expert=(
                        "A deployed artifact that is large and shifts subtly "
                        "between versions. Fleet tooling must know which build "
                        "is where, replace it without a 60 GB download on a "
                        "poor link, and roll back on regression. See the "
                        "CloudIQ twin for the infrastructure equivalent."
                    ),
                ),
            ),
            CatalogOption(
                id="support",
                name="ProSupport and deployment services",
                summary=(
                    "Commercial support programs covering the workstation "
                    "and its accelerator."
                ),
                details=(
                    "Standard commercial workstation support, extended to a "
                    "component category that is new enough that the useful "
                    "part is often advisory rather than break-fix: sizing "
                    "the memory pool against the models a team actually "
                    "intends to run, and validating that a quantized model "
                    "still performs on the task it was chosen for."
                ),
            ),
        ],
    ),
]
