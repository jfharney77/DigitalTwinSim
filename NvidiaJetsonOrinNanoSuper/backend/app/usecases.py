"""Use-case build sheets for the Jetson Orin Nano Super Developer Kit twin —
backend data. Every ``category_id``/``option_id`` must resolve against
catalog.py (enforced in tests/test_catalog.py). The three organisations are
representative, not named customers; the second rests on NVIDIA's statement
that existing kits take the update. Counts, watts and rates in the outcomes
are illustrative unless labelled as NVIDIA's."""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="twenty-kits-already-on-the-bench",
        title="A teaching lab makes twenty existing kits Super in an afternoon",
        summary=(
            "Representative. A university robotics lab bought the original "
            "developer kit in 2023. The upgrade is an SD card image, and "
            "the purchase order for it is empty."
        ),
        narrative=[
            (
                "The lab has twenty Jetson Orin Nano Developer Kits from "
                "before the Super announcement. NVIDIA says those kits get "
                "the same gain from the software update, so the lab "
                "flashes JetPack 6.2 with the Super configuration onto "
                "each kit. The table nvpmodel reads now has a 25 W row "
                "and MAXN SUPER, and the default mode is 25 W."
            ),
            (
                "This is the trace's claim lived twenty times. The parts "
                "list of each kit is the one it had in 2023, and the "
                "hardware changed counter is zero. What the lab does "
                "check is heat: the kits sit in student-built enclosures, "
                "and NVIDIA's own guidance is to confirm a thermal design "
                "before relying on the new modes. Two enclosures with "
                "blocked vents are the only things that need a "
                "screwdriver."
            ),
        ],
        config=[
            UseCaseItem(category_id="kit", option_id="original-devkit-updated", qty=20,
                        rationale="The hardware is already owned; the update is the product."),
            UseCaseItem(category_id="software", option_id="jetpack-6-2", qty=20,
                        rationale="The release that carries the Super power-mode table."),
            UseCaseItem(category_id="power-mode", option_id="mode-25w-row", qty=20,
                        rationale="The new default: a budget, so behaviour is predictable across twenty benches."),
            UseCaseItem(category_id="thermal", option_id="fan-cool", qty=20,
                        rationale="More heat through the same heatsink; the earlier fan curve buys margin."),
            UseCaseItem(category_id="models", option_id="model-vit", qty=20,
                        rationale="The course is computer vision; NVIDIA measured 1.43 to 1.69 times on ViTs."),
            UseCaseItem(category_id="storage", option_id="microsd", qty=20,
                        rationale="Reflashing is the whole upgrade procedure; the Super rows need the Super flashing configuration."),
        ],
        outcomes=[
            Stat(label="Parts bought", value="0"),
            Stat(label="Hardware changed, per kit", value="0"),
            Stat(label="Rows in the mode table", value="15 W and 7 W before; 15 W, 25 W and MAXN SUPER after"),
            Stat(label="Vision-transformer gain (NVIDIA's benchmarks)", value="1.43 to 1.69 times"),
        ],
    ),
    UseCase(
        id="battery-robot-two-rows",
        title="A battery robot that patrols at 15 W and answers at 25 W",
        summary=(
            "Representative. A mobile robot spends most of its shift "
            "moving and little of it talking, and uses the mode table as "
            "a throttle on its battery."
        ),
        narrative=[
            (
                "A small warehouse robot carries the kit's module and a "
                "battery. Most of the time it navigates, and its language "
                "model is idle or answering short status questions. The "
                "integrator leaves it in the 15 W row, where the trace "
                "shows about 1.9 tokens per joule, and has the "
                "application call nvpmodel to select the 25 W row when a "
                "person starts a conversation and waiting matters."
            ),
            (
                "The switch takes one command and, by NVIDIA's reboot "
                "rule and its shipped mode file, needs no restart, so "
                "nothing in memory is lost. The cost is the one the trace dwells "
                "on: at 25 W the same model returns about 1.6 tokens per "
                "joule and the heatsink runs some 18 C warmer "
                "(illustrative figures). The robot switches back when the "
                "conversation ends. Its hardware is the same in both "
                "states, so one unit is qualified, not two."
            ),
        ],
        config=[
            UseCaseItem(category_id="module", option_id="orin-nano-8gb", qty=1,
                        rationale="The module the kit carries; the product moves it to its own carrier."),
            UseCaseItem(category_id="power-mode", option_id="mode-15w-row", qty=1,
                        rationale="The patrol mode: the better tokens per joule."),
            UseCaseItem(category_id="power-mode", option_id="mode-25w-row", qty=1,
                        rationale="The conversation mode: about 1.4 times the rate, by this twin's interpolation."),
            UseCaseItem(category_id="power-input", option_id="battery-supply", qty=1,
                        rationale="Energy is the scarce thing, which is what makes the lower row worth keeping."),
            UseCaseItem(category_id="models", option_id="model-llama-3b", qty=1,
                        rationale="Fits the 8 GB with room for navigation software beside it."),
            UseCaseItem(category_id="io", option_id="csi-cameras", qty=2,
                        rationale="Two cameras for navigation on the carrier's two connectors."),
            UseCaseItem(category_id="runtime", option_id="mlc-llm", qty=1,
                        rationale="Four-bit weights, as in NVIDIA's own benchmarks."),
        ],
        outcomes=[
            Stat(label="Rate at 15 W / 25 W", value="27.7 (NVIDIA, original configuration) / about 39 tokens/s (interpolated)"),
            Stat(label="Tokens per joule at 15 W / 25 W", value="About 1.9 / 1.6 (illustrative watts)"),
            Stat(label="Reboots to change mode", value="0"),
            Stat(label="Hardware variants to qualify", value="1"),
        ],
    ),
    UseCase(
        id="which-model-fits-eight-gigabytes",
        title="A local assistant chosen by what fits in 8 GB",
        summary=(
            "Representative. A team building an offline voice assistant "
            "finds that the model decision is made by the memory, and "
            "the power mode only tunes the result."
        ),
        narrative=[
            (
                "The team wants the largest model the kit will run with "
                "no network. The 8 GB is shared by the system, the "
                "speech components and the language model, so the "
                "arithmetic comes first: weights at four bits each, plus "
                "working space, beside everything else. An 8-billion-"
                "parameter model fits, and NVIDIA benchmarks one on this "
                "module at 14.0 tokens per second before the update and "
                "19.1 after. A model whose weights need 7 GB does not "
                "fit, and no power mode changes that."
            ),
            (
                "Only then does the mode matter. In MAXN SUPER the 8B "
                "model reaches NVIDIA's 19.1 tokens per second if the "
                "enclosure can shed the heat; in the 25 W row it is "
                "slower and predictable. The team ships a 3B model for "
                "speed and keeps the 8B as an option. The DellProMaxPlus "
                "and DellProMaxGB10 twins tell the same story with 64 GB "
                "and 128 GB: capacity decides which models run, and "
                "everything else decides how fast."
            ),
        ],
        config=[
            UseCaseItem(category_id="kit", option_id="super-devkit", qty=1,
                        rationale="The kit as the development target: $249 at launch, $399 since July 2026."),
            UseCaseItem(category_id="models", option_id="model-llama-3b", qty=1,
                        rationale="The default: 27.7 to 43.1 tokens per second by NVIDIA's benchmark."),
            UseCaseItem(category_id="models", option_id="model-llama-8b", qty=1,
                        rationale="The larger option that still fits: 14.0 to 19.1 tokens per second (NVIDIA)."),
            UseCaseItem(category_id="power-mode", option_id="mode-maxn-super-row", qty=1,
                        rationale="The top of the table, used with the enclosure's thermal margin checked."),
            UseCaseItem(category_id="storage", option_id="nvme-2280", qty=1,
                        rationale="Several model files, loaded quickly."),
            UseCaseItem(category_id="power-input", option_id="bundled-supply", qty=1,
                        rationale="Mains powered; the supply covers the module and its peripherals."),
        ],
        outcomes=[
            Stat(label="Memory in every mode", value="8 GB, shared by CPU and GPU"),
            Stat(label="Llama 3.1 8B (NVIDIA's benchmark)", value="14.0 tokens/s original, 19.1 Super"),
            Stat(label="Models gained by changing mode", value="0"),
            Stat(label="Tokens sent to a server", value="0"),
        ],
    ),
]
