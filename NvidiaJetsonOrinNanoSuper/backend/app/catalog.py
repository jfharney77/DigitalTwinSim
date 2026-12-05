"""Components and options for the Jetson Orin Nano Super Developer Kit twin
— backend data.

Each category maps to regions of the map through ``region_ids`` (checked in
tests/test_catalog.py). Option facts follow NVIDIA's JetPack 6.2 Super Mode
blog post, the Jetson Linux Developer Guide (r36.4.3, checked against
r39.2.2), NVIDIA's shipped nvpmodel file, its announcement, product page,
datasheet, carrier board specification and developer-kit user guide, and
CNX Software's reports; anything else is labelled as this twin's reading. Benchmark figures are NVIDIA's.
Watts quoted for components are illustrative unless they are a mode budget.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="kit",
        name="Developer kit",
        blurb=(
            "A Jetson Orin Nano 8GB module on NVIDIA's reference carrier "
            "board, with a heatsink and fan. The Super kit and the kit "
            "sold before it are the same hardware; what differs is the "
            "software each shipped with, and the price."
        ),
        limits="One module socket; the developer-kit module is not sold for production use",
        region_ids=["cpu", "gpu", "memory", "pmic", "cooling"],
        options=[
            CatalogOption(
                id="super-devkit",
                name="Jetson Orin Nano Super Developer Kit",
                summary="Announced December 17, 2024, at $249; $399 since July 2026.",
                details=(
                    "The kit this twin draws. NVIDIA halved the price of "
                    "its predecessor ($499) and quoted 67 INT8 TOPS, up "
                    "from 40, and up to 1.7 times the generative AI "
                    "performance; those are NVIDIA's claims. It is sold "
                    "through NVIDIA's partners. Early stock was short "
                    "(buyers on NVIDIA's forum reported waits into April "
                    "2025; read second-hand). In July 2026 NVIDIA raised "
                    "Jetson prices and the kit went to $399, as CNX "
                    "Software reported on July 22, 2026; NVIDIA gave no "
                    "reason, and its December 2024 datasheet still prints "
                    "$249."
                ),
            ),
            CatalogOption(
                id="original-devkit-updated",
                name="Original Jetson Orin Nano Developer Kit, updated",
                summary="The 2023 kit reflashed with the Super configuration.",
                details=(
                    L(
                        standard=(
                            "NVIDIA says owners of the original kit get the same "
                            "gain by upgrading the software (JetPack 6.1 revision "
                            "1 or later). This option is the "
                            "twin's argument as a line item: the parts list is "
                            "the one already on the bench, and the hardware "
                            "changed counter is zero."
                        ),
                        novice=(
                            "This is the kit that was on sale before the Super kit. "
                            "NVIDIA says its owners get the same improvement by "
                            "updating the software to JetPack 6.1 revision 1 or a "
                            "later version. JetPack is NVIDIA's package of system "
                            "software for these boards. This entry is the twin's "
                            "whole argument written as one line in a catalog. The "
                            "list of parts is the one already sitting on the bench, "
                            "and the counter of hardware changes reads zero."
                        ),
                        expert=(
                            "Owners of the original kit get the same gain from "
                            "JetPack 6.1 rev. 1 or later (NVIDIA). The twin's "
                            "argument as a line item: same parts list, hardware "
                            "changed counter at zero."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="module",
        name="Module",
        blurb=(
            "The small board that holds the processor, the GPU and the "
            "memory. Jetson Orin modules share a connector, and the Super "
            "update added rows to more than one module's table."
        ),
        limits="Memory is soldered to the module; a larger pool means a different module",
        region_ids=["cpu", "gpu", "memory"],
        options=[
            CatalogOption(
                id="orin-nano-8gb",
                name="Jetson Orin Nano 8GB",
                summary="Six Cortex-A78AE cores, 1,024 CUDA cores, 8 GB unified.",
                details=(
                    L(
                        standard=(
                            "The module in the kit. NVIDIA's table for it after "
                            "the update: 40 to 67 INT8 TOPS (sparse), GPU clock "
                            "625 MHz to 1,020 MHz, CPU 1.5 to 1.7 GHz, memory "
                            "bandwidth 68 to 102 GB/s. The trace runs on it."
                        ),
                        novice=(
                            "The small board, or module, that comes in the kit. "
                            "NVIDIA's table shows what the update did for it. Its "
                            "rated AI speed went from 40 to 67 TOPS, a unit meaning "
                            "trillions of operations per second, measured with a "
                            "particular simplified kind of arithmetic (INT8, sparse). "
                            "The top speed of its graphics processor's clock went "
                            "from 625 MHz to 1,020 MHz. Its main processor went from "
                            "1.5 to 1.7 GHz. The rate at which data can move in and "
                            "out of memory went from 68 to 102 GB per second. The "
                            "sequence in this twin runs on this module."
                        ),
                        expert=(
                            "The kit's module. After the update per NVIDIA: 40 to 67 "
                            "INT8 TOPS (sparse), GPU 625 to 1,020 MHz, CPU 1.5 to 1.7 "
                            "GHz, memory bandwidth 68 to 102 GB/s. The trace runs on "
                            "it."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="orin-nano-4gb",
                name="Jetson Orin Nano 4GB",
                summary="Half the memory and half the GPU; 34 TOPS in Super mode.",
                details=(
                    "The smaller module also received Super rows (34 "
                    "INT8 TOPS sparse, NVIDIA). With 4 GB "
                    "shared with the system, the model in this twin's "
                    "trace would be a tight fit; that is this twin's "
                    "arithmetic, not a published result."
                ),
            ),
            CatalogOption(
                id="orin-nx-16gb",
                name="Jetson Orin NX 16GB",
                summary="A larger module: 16 GB and 157 TOPS in Super mode.",
                details=(
                    L(
                        standard=(
                            "The step up when the limit is capacity. It received "
                            "Super rows in the same update (157 INT8 TOPS "
                            "sparse, NVIDIA). Fitting it is a hardware "
                            "change: the parts list differs, which is exactly "
                            "what a power mode never does. NVIDIA's carrier "
                            "specification says the kit's carrier does not "
                            "support that module's 40 W MAXN SUPER mode."
                        ),
                        novice=(
                            "The next module up, for when what you have run out of is "
                            "memory. It was given new, faster rows in the same "
                            "update, and NVIDIA rates it at 157 TOPS (INT8, sparse), "
                            "a measure of AI speed. Fitting it means changing a "
                            "physical part. The parts list is different afterwards. "
                            "That is exactly the thing a power mode never does. There "
                            "is one more catch. NVIDIA's specification for the kit's "
                            "base board, the carrier, says that board does not "
                            "support this module's fastest mode, the 40 watt MAXN "
                            "SUPER."
                        ),
                        expert=(
                            "The step up when capacity is the limit; Super rows in "
                            "the same update (157 INT8 TOPS sparse, NVIDIA). A "
                            "hardware change, which a power mode never is. The kit's "
                            "carrier does not support its 40 W MAXN SUPER mode "
                            "(NVIDIA's carrier specification)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-mode",
        name="Power mode",
        blurb=(
            "A row of the table nvpmodel applies: the number of CPU "
            "cores online and maximum clocks for the CPU, the GPU and "
            "the memory controller, qualified by NVIDIA to keep the "
            "module inside the row's watt budget. The mode is stored "
            "and survives a power cycle."
        ),
        limits="Rows come from the flashed configuration; custom rows are capped by the MAXN limits",
        region_ids=["mode-15w", "mode-25w", "mode-maxn", "nvpmodel"],
        options=[
            CatalogOption(
                id="mode-15w-row",
                name="15 W (nvpmodel -m 0)",
                summary="Six cores, CPU 1,497.6 MHz, GPU 612 MHz, memory 2,133 MHz.",
                details=(
                    "The row the trace boots in, and close to the best "
                    "row the kit had before the update. The most tokens "
                    "per joule of the two modes the trace uses."
                ),
            ),
            CatalogOption(
                id="mode-25w-row",
                name="25 W (nvpmodel -m 1, the default)",
                summary="Six cores, CPU 1,344 MHz, GPU 918 MHz, memory 3,199 MHz.",
                details=(
                    L(
                        standard=(
                            "The row the Super update added and made the "
                            "default. It raises the GPU and memory clocks by "
                            "half and lowers the CPU cap. NVIDIA publishes no "
                            "benchmark for this row; the trace's 39 tokens per "
                            "second is an interpolation."
                        ),
                        novice=(
                            "A power mode is one row in a table of limits, and this "
                            "is the row the Super update added. It is also the one "
                            "the board now starts in unless told otherwise. Compared "
                            "with the 15 watt row, it lets the graphics processor's "
                            "clock and the memory's clock run half as fast again, and "
                            "it lowers the limit on the main processor. NVIDIA does "
                            "not publish a speed test for this row. The 39 tokens per "
                            "second shown in the sequence is this twin's own "
                            "estimate, worked out from the figures either side of it. "
                            "A token is a piece of a word that a language model "
                            "produces."
                        ),
                        expert=(
                            "The row the Super update added and made default: GPU and "
                            "memory clocks up by half, CPU cap down. NVIDIA publishes "
                            "no benchmark for it; the trace's 39 tokens per second is "
                            "an interpolation."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mode-maxn-super-row",
                name="MAXN SUPER (nvpmodel -m 2)",
                summary="No budget; CPU 1,728 MHz, GPU 1,020 MHz, memory 3,199 MHz.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's uncapped mode, and the top of the table "
                            "its headline figures refer to (the last is this "
                            "twin's reading). NVIDIA warns that "
                            "the module is throttled to a lower frequency if its "
                            "power exceeds the thermal design budget, so the "
                            "mode is not guaranteed to be fastest; its Developer "
                            "Guide calls the mode experimental and advises "
                            "against long heavy workloads in it. With no "
                            "budget there is nothing for the over-budget counter "
                            "to compare with, which is why the trace stays out "
                            "of it."
                        ),
                        novice=(
                            "NVIDIA's mode with no power limit. It is the top row of "
                            "the table, and this twin reads NVIDIA's headline figures "
                            "as coming from it. NVIDIA gives a warning with it. If "
                            "the module's power goes above what its cooling was "
                            "designed for, the module is slowed to a lower clock "
                            "speed. So this mode is not guaranteed to be the fastest. "
                            "NVIDIA's Developer Guide calls the mode experimental and "
                            "advises against long, heavy work in it. The sequence in "
                            "this twin stays out of this row for a simple reason. One "
                            "of its counters compares power used against a limit, and "
                            "here there is no limit to compare with."
                        ),
                        expert=(
                            "Uncapped, and the top of the table NVIDIA's headline "
                            "figures refer to (this twin's reading). NVIDIA warns of "
                            "throttling past the thermal design budget and its "
                            "Developer Guide calls the mode experimental. No budget "
                            "means nothing for the over-budget counter to compare "
                            "with, so the trace stays out."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mode-7w-original",
                name="7 W (original table only)",
                summary="Four cores, CPU 960 MHz, GPU 408 MHz.",
                details=(
                    "The low row of the table the kit shipped with "
                    "before the update. The Super table does not list "
                    "it, although NVIDIA's product page still describes "
                    "the kit's range as 7 W to 25 W."
                ),
            ),
            CatalogOption(
                id="mode-custom",
                name="A custom row",
                summary="Your own budget and caps in /etc/nvpmodel.conf.",
                details=(
                    "NVIDIA documents custom modes and offers a Power "
                    "Estimator tool that writes them. A product on a "
                    "fixed power supply or a sealed enclosure usually "
                    "ends up here, with caps chosen for its own heatsink."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="System software",
        blurb=(
            "JetPack is NVIDIA's software for Jetson: Jetson Linux, "
            "drivers, CUDA, TensorRT. The Super power-mode table arrives "
            "in it."
        ),
        limits="The Super rows need the Super flashing configuration",
        region_ids=["jetpack"],
        options=[
            CatalogOption(
                id="jetpack-6-2",
                name="JetPack 6.2",
                summary="Released January 16, 2025; carries the Super rows.",
                details=(
                    "The release that brought Super mode to Orin Nano "
                    "and Orin NX production modules, and the one this "
                    "twin's table is read from. The developer kit got "
                    "the new mode a month earlier on JetPack 6.1 "
                    "(revision 1), where NVIDIA named the top mode MAXN. "
                    "The latest JetPack 6 is 6.2.3 (Jetson Linux 36.5.2, "
                    "August 2026); its guide lists the same rows."
                ),
            ),
            CatalogOption(
                id="jetpack-7-2",
                name="JetPack 7.2 (Jetson Linux 39.2)",
                summary="The current line, November 2026; the same rows.",
                details=(
                    "Jetson Linux 39.2 (June 2026) brought the Orin "
                    "modules onto JetPack 7; 39.2.2 followed in November "
                    "2026. NVIDIA's guide for it lists the same five rows "
                    "for this module. On NVIDIA's forum, buyers who "
                    "installed 7.2 from the ISO image found the Super "
                    "rows missing and the GPU held at 624.75 MHz; an "
                    "NVIDIA moderator called it a bug in that image and "
                    "said flashing with SDK Manager gives Super mode."
                ),
            ),
            CatalogOption(
                id="jetpack-5-1-5",
                name="JetPack 5.1.5",
                summary="The older software line, also given Super mode.",
                details=(
                    "NVIDIA said JetPack 5.1.5 would enable Super mode "
                    "for Orin NX and Orin Nano as well, for products "
                    "that have not moved to JetPack 6."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="models",
        name="Models that fit",
        blurb=(
            "The 8 GB pool is shared by the system, the weights and the "
            "runtime. A power mode changes how fast a model runs and "
            "never whether it fits. The rates below are NVIDIA's "
            "JetPack 6.2 benchmarks for the Orin Nano 8GB, original "
            "against Super."
        ),
        limits="8 GB in every mode; the sizes this twin quotes are illustrative",
        region_ids=["memory", "gpu"],
        options=[
            CatalogOption(
                id="model-llama-3b",
                name="Llama 3.2 3B (INT4)",
                summary="27.7 to 43.1 tokens per second (NVIDIA).",
                details=(
                    "The model in the trace. About 2 GB of weights at "
                    "four bits each, by this twin's estimate, which "
                    "leaves most of the pool free."
                ),
            ),
            CatalogOption(
                id="model-llama-8b",
                name="Llama 3.1 8B (INT4)",
                summary="14.0 to 19.1 tokens per second (NVIDIA).",
                details=(
                    "A larger model that still fits. Its gain, 1.37 "
                    "times, is smaller than the 3B model's 1.55 times: "
                    "the same new row, a different workload."
                ),
            ),
            CatalogOption(
                id="model-vit",
                name="Vision transformer (CLIP ViT-B/16, FP16)",
                summary="95 to 161 frames per second (NVIDIA).",
                details=(
                    "NVIDIA ran vision transformers with TensorRT at "
                    "16-bit precision and saw gains of 1.43 to 1.69 "
                    "times on this module. Vision is what most Jetson "
                    "kits are bought for."
                ),
            ),
            CatalogOption(
                id="model-too-large",
                name="A model that needs more than the pool",
                summary="Does not fit at 15 W, 25 W or MAXN SUPER.",
                details=(
                    L(
                        standard=(
                            "Weights of 7 GB plus the system's share exceed 8 GB "
                            "(this twin's arithmetic, with an illustrative 1.6 GB "
                            "for the system). The remedy is a smaller or more "
                            "tightly quantized model, or a module with more "
                            "memory. No row of the mode table helps."
                        ),
                        novice=(
                            "A language model whose stored values, called weights, "
                            "take 7 GB will not fit. Add the memory the system itself "
                            "needs and the total is more than the 8 GB on the board. "
                            "That sum is this twin's own, using an illustrative 1.6 "
                            "GB for the system. There are two ways out. Use a smaller "
                            "model, or one whose weights are stored more compactly "
                            "(quantized). Or use a module with more memory. Changing "
                            "the power mode does not help, whichever row you choose."
                        ),
                        expert=(
                            "7 GB of weights plus the system's share exceeds 8 GB "
                            "(this twin's arithmetic, illustrative 1.6 GB system). "
                            "Remedy: smaller or tighter-quantized model, or more "
                            "memory. No mode row helps."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb=(
            "The kit boots from a microSD card on the module and has M.2 "
            "slots on the carrier for NVMe drives."
        ),
        limits="microSD on the module; M.2 Key-M 2280 (PCIe 3.0 x4) and 2230 (x2) on the carrier",
        region_ids=["sd-card", "m2-nvme"],
        options=[
            CatalogOption(
                id="microsd",
                name="microSD card",
                summary="The default boot device.",
                details=(
                    "Enough to start. Loading multi-gigabyte model files "
                    "from it is slow, which only affects the trace's "
                    "load step."
                ),
            ),
            CatalogOption(
                id="nvme-2280",
                name="NVMe SSD in the 2280 slot",
                summary="Four PCIe 3.0 lanes for the system and the models.",
                details=(
                    "The usual upgrade. It is a hardware change in the "
                    "ordinary sense, and it changes load time, not "
                    "generation rate."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="thermal",
        name="Cooling",
        blurb=(
            "The kit's heatsink and fan are the same before and after "
            "the update, and a higher mode sends more heat through them."
        ),
        limits="Software throttling at 99 C, hardware throttling at 103 C (Jetson Linux Developer Guide)",
        region_ids=["cooling"],
        options=[
            CatalogOption(
                id="fan-quiet",
                name="Fan profile: quiet",
                summary="The default profile on Orin Nano.",
                details=(
                    "The profile is keyed to thermal margin, "
                    + term("thermal margin", "the distance between the chip's temperature and its limit")
                    + ": the fan is off while the margin is large and steps up "
                    "to 4,000 and then 6,000 rpm as it shrinks."
                ),
            ),
            CatalogOption(
                id="fan-cool",
                name="Fan profile: cool",
                summary="Reaches full speed earlier.",
                details=(
                    "Set in /etc/nvfancontrol.conf. The choice for "
                    "sustained work in the 25 W or MAXN SUPER rows, at "
                    "the cost of noise."
                ),
            ),
            CatalogOption(
                id="custom-thermal",
                name="Your own enclosure",
                summary="A product's heatsink, checked against the new modes.",
                details=(
                    L(
                        standard=(
                            "NVIDIA tells designers to confirm that an existing "
                            "thermal design can take the new power modes and "
                            "points to an updated Thermal Design Guide. This is "
                            "the one place where the software update can ask "
                            "for a hardware answer."
                        ),
                        novice=(
                            "This entry is for people designing their own product "
                            "around the module. NVIDIA tells them to confirm that the "
                            "cooling they already have can cope with the new power "
                            "modes, and points them to an updated Thermal Design "
                            "Guide. In the whole story of this update, this is the "
                            "one place where a change made in software can require an "
                            "answer made of hardware."
                        ),
                        expert=(
                            "NVIDIA tells designers to confirm an existing thermal "
                            "design against the new modes and points to an updated "
                            "Thermal Design Guide. The one place the software update "
                            "can ask for hardware."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power-input",
        name="Power input",
        blurb=(
            "The carrier takes DC on a barrel jack. The supply has to "
            "cover the module's mode budget plus the carrier, a drive "
            "and whatever the USB ports feed."
        ),
        limits="5.5 mm x 2.5 mm barrel jack, 9 to 20 V (NVIDIA carrier board specification)",
        region_ids=["dc-jack"],
        options=[
            CatalogOption(
                id="bundled-supply",
                name="Bundled power supply",
                summary="19 V (NVIDIA); described by owners as 45 W.",
                details=(
                    "NVIDIA's carrier board specification and user guide "
                    "say a 19 V supply is included. The 45 W rating is "
                    "second-hand (owners on NVIDIA's forum report a label "
                    "of 19 V, 2.37 A); NVIDIA's documents give no "
                    "wattage. A 45 W supply leaves a 25 W module room "
                    "for peripherals."
                ),
            ),
            CatalogOption(
                id="battery-supply",
                name="Battery or vehicle supply",
                summary="For a robot: the reason the 15 W row stays useful.",
                details=(
                    L(
                        standard=(
                            "On a battery the figure that matters is tokens per "
                            "joule, which the trace shows is better in the 15 W "
                            "row. The carrier's jack accepts 9 to 20 V (NVIDIA); "
                            "a pack has to stay inside that as it discharges."
                        ),
                        novice=(
                            "When the board runs from a battery, the number to watch "
                            "is how much work it gets from each unit of energy. For a "
                            "language model that is tokens per joule, where a token "
                            "is a piece of a word and a joule is a unit of energy. "
                            "The sequence shows this figure is better in the 15 watt "
                            "row. There is also an electrical limit to respect. "
                            "NVIDIA says the power socket on the base board accepts "
                            "between 9 and 20 volts. A battery's voltage falls as it "
                            "runs down, and it has to stay inside that range the "
                            "whole time."
                        ),
                        expert=(
                            "On battery the figure is tokens per joule, better in the "
                            "15 W row per the trace. The jack accepts 9 to 20 V "
                            "(NVIDIA), and a pack must stay inside that as it "
                            "discharges."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="io",
        name="Ports and sensors",
        blurb=(
            "What the carrier board adds around the module: USB, "
            "display, network, cameras, and pins for motors and sensors."
        ),
        limits="4 x USB 3.2 Type-A, 1 x USB-C (data), DisplayPort, GbE, 2 x CSI, 40-pin header",
        region_ids=["ports", "csi", "header"],
        options=[
            CatalogOption(
                id="csi-cameras",
                name="MIPI CSI cameras",
                summary="Two 22-pin connectors.",
                details=(
                    "CAM0 carries two lanes and CAM1 two or four. A "
                    "15-to-22-pin cable adapts older camera modules."
                ),
            ),
            CatalogOption(
                id="usb-display-network",
                name="USB, DisplayPort and Ethernet",
                summary="A desktop's worth of ports for development.",
                details=(
                    "The Type-A ports are 10 Gb/s host ports; the Type-C "
                    "port is for data and recovery and does not carry "
                    "video. Display output is DisplayPort only."
                ),
            ),
            CatalogOption(
                id="gpio-header",
                name="40-pin header",
                summary="General-purpose pins, UART, SPI, I2C, I2S.",
                details=(
                    "For wiring the kit into a robot or instrument."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="runtime",
        name="Inference software",
        blurb=(
            "The libraries that run a model on the GPU. NVIDIA's "
            "published Super benchmarks name the ones it used."
        ),
        limits="Benchmarks are NVIDIA's own, on its own software stack",
        region_ids=["gpu", "jetpack"],
        options=[
            CatalogOption(
                id="mlc-llm",
                name="MLC for language models",
                summary="NVIDIA's LLM benchmarks ran at INT4 through MLC.",
                details=(
                    "Four-bit weights are what make a 3B or 8B model fit "
                    "in the shared 8 GB with room to work."
                ),
            ),
            CatalogOption(
                id="tensorrt",
                name="TensorRT for vision models",
                summary="NVIDIA's ViT benchmarks ran at FP16 through TensorRT.",
                details=(
                    "TensorRT compiles a network for the GPU in the "
                    "module. It ships in JetPack."
                ),
            ),
        ],
    ),
]
