"""The Pro Max with GB10 as a menu: what is fixed, what you choose, and why.

Almost everything inside one unit is fixed by the GB10 chip. The choices
are few (memory size, drive size) and then one large one: one unit or two,
and how the two are joined. Categories map to anatomy regions via
``region_ids``; ``tests/test_catalog.py`` checks every id resolves.
"""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Platform",
        blurb=(
            "Dell sells two desktop machines on NVIDIA Grace Blackwell "
            "chips. They differ by a factor of about six in memory and "
            "more than that in price, power and size."
        ),
        limits="One GB10 chip per unit; the unit is not upgradable after purchase.",
        region_ids=["memory-a", "cpu-a", "gpu-a"],
        options=[
            CatalogOption(
                id="promax-gb10",
                name="Dell Pro Max with GB10 (FCM1253)",
                summary="A 150 mm box with 128 GB of memory shared by CPU and GPU; Dell's build of NVIDIA DGX Spark.",
                details=L(
                    standard=(
                        "The subject of this twin. It has been on sale since "
                        "October 2025 as the Dell Pro Max with GB10; Dell's US "
                        "store page now titles the same model Dell Pro "
                        "Precision with GB10. Dell says one unit supports models up to 200 "
                        "billion parameters and two linked units 400 billion. "
                        "Those are Dell's claims; at 4 bits per weight they "
                        "are 100 GB and 200 GB, which is what makes them fit."
                    ),
                    novice=(
                        "This is the machine the twin is about. It has been on sale "
                        "since October 2025 as the Dell Pro Max with GB10, and Dell's "
                        "US store page now gives the same model the title Dell Pro "
                        "Precision with GB10. An AI model is made of numbers called "
                        "parameters, or weights, and a bigger model has more of them. "
                        "Dell says one unit can run models of up to 200 billion "
                        "parameters, and two units linked together can run models of up "
                        "to 400 billion. Those are Dell's claims. They work out if each "
                        "weight is stored in 4 bits, which is half a byte. Then 200 "
                        "billion weights take 100 GB and 400 billion take 200 GB, and "
                        "those sizes fit in the memory of one unit and of two."
                    ),
                    expert=(
                        "On sale since October 2025 as Dell Pro Max with GB10; Dell's "
                        "US store now titles it Dell Pro Precision with GB10. Dell "
                        "claims 200B parameters on one unit and 400B on two linked: 100 "
                        "GB and 200 GB at 4 bits per weight."
                    ),
                ),
            ),
            CatalogOption(
                id="promax-gb300",
                name="Dell Pro Max with GB300",
                summary="The deskside sibling: 748 GB of coherent memory in one tower.",
                details=L(
                    standard=(
                        "A different machine with a different answer to the "
                        "same problem, and the subject of the DellProMaxGB300 "
                        "twin. Its CPU memory and GPU memory are joined by "
                        "NVLink-C2C (a chip-to-chip link) into one coherent "
                        "address space, so a large model is mapped once and "
                        "nothing is split by software. Two GB10 units reach 256 "
                        "GB by cabling two computers together; the GB300 "
                        "reaches 748 GB inside one."
                    ),
                    novice=(
                        "This is a different machine that solves the same problem in a "
                        "different way. The DellProMaxGB300 twin is about it. Inside "
                        "it, the memory that belongs to the processor and the memory "
                        "that belongs to the graphics chip are joined by NVLink-C2C, a "
                        "direct link from one chip to the other. The two memories then "
                        "behave as one, with a single set of addresses. A large model "
                        "is placed in that memory once, and no software has to split it "
                        "up. Two GB10 units reach 256 GB by connecting two separate "
                        "computers with a cable. The GB300 reaches 748 GB inside one "
                        "computer."
                    ),
                    expert=(
                        "The DellProMaxGB300 twin's machine: CPU and GPU memory joined "
                        "by NVLink-C2C into one coherent address space, so a model maps "
                        "once with no software split. Two GB10s cable to 256 GB; the "
                        "GB300 has 748 GB in one box."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="chip",
        name="Processor",
        blurb=(
            "One chip holds the CPU and the GPU. There is nothing to "
            "choose, and it explains why the memory is shared."
        ),
        limits="Fixed: NVIDIA GB10, 140 W thermal design power (NVIDIA's figure).",
        region_ids=["cpu-a", "gpu-a", "cpu-b", "gpu-b"],
        options=[
            CatalogOption(
                id="gb10-soc",
                name="NVIDIA GB10",
                summary="20 Arm cores and a Blackwell GPU on one system-on-chip.",
                details=L(
                    standard=(
                        "A system-on-chip (SoC: processor, graphics and "
                        "supporting logic on one piece of silicon). The CPU "
                        "side has ten Cortex-X925 performance cores and ten "
                        "Cortex-A725 efficiency cores; the GPU side is a "
                        "Blackwell-generation GPU. NVIDIA quotes up to 1 "
                        "petaFLOP at 4-bit precision and footnotes it as "
                        "theoretical, using sparsity. For large models the "
                        "number that matters more is memory bandwidth."
                    ),
                    novice=(
                        "The GB10 is a system-on-chip, or SoC. That means the main "
                        "processor (CPU), the graphics processor (GPU) and the circuits "
                        "that support them are all on one piece of silicon. The CPU "
                        "part has twenty cores of a design called Arm. Ten are "
                        "Cortex-X925 cores, built for speed, and ten are Cortex-A725 "
                        "cores, built to use little power. The GPU part belongs to "
                        "NVIDIA's Blackwell generation. NVIDIA says it can do up to 1 "
                        "petaFLOP, a million billion calculations a second, on numbers "
                        "stored in 4 bits. A footnote says the figure is theoretical "
                        "and relies on sparsity, which means skipping values that are "
                        "zero. For large models a different number matters more: memory "
                        "bandwidth, the speed at which the chip can read the model out "
                        "of memory."
                    ),
                    expert=(
                        "SoC: ten Cortex-X925 and ten Cortex-A725 cores plus a "
                        "Blackwell-generation GPU. NVIDIA quotes up to 1 petaFLOP at "
                        "FP4, footnoted as theoretical with sparsity. For large models "
                        "memory bandwidth matters more."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="Unified memory",
        blurb=(
            "The pool a model must fit in. It is soldered, so this is "
            "decided at purchase."
        ),
        limits="64 GB or 128 GB per unit; not upgradable. About 273 GB/s.",
        region_ids=["memory-a", "memory-b"],
        options=[
            CatalogOption(
                id="lpddr5x-128",
                name="128 GB LPDDR5X",
                summary="The configuration every model-size claim assumes.",
                details=L(
                    standard=(
                        "128 GB of LPDDR5X (low-power DDR5X) at up to 8,533 "
                        "MT/s, about 273 GB/s by NVIDIA's figure. NVIDIA calls "
                        "it coherent unified system memory: CPU and GPU share "
                        "it, so there is no separate graphics memory. For a "
                        "memory-bound decode, tokens per second is roughly "
                        "this bandwidth divided by the bytes a token reads."
                    ),
                    novice=(
                        "The unit has 128 GB of LPDDR5X, a low-power kind of memory "
                        "that is soldered to the board. It transfers data at up to "
                        "8,533 MT/s (megatransfers per second), which NVIDIA says works "
                        "out at about 273 GB every second. NVIDIA calls it coherent "
                        "unified system memory. That means the main processor and the "
                        "graphics processor share the same memory, and there is no "
                        "separate memory for graphics. When a large model writes text, "
                        "it produces one small piece at a time, called a token, and for "
                        "each token it has to read through its weights in memory. So "
                        "the number of tokens per second is roughly the 273 GB a second "
                        "divided by the number of bytes read for each token."
                    ),
                    expert=(
                        "128 GB LPDDR5X at up to 8,533 MT/s, about 273 GB/s (NVIDIA). "
                        "Coherent unified system memory shared by CPU and GPU. For "
                        "memory-bound decode, tokens/s is roughly bandwidth over bytes "
                        "read per token."
                    ),
                ),
            ),
            CatalogOption(
                id="lpddr5x-64",
                name="64 GB LPDDR5X",
                summary="A smaller configuration Dell now lists; it halves what fits.",
                details=(
                    "Dell's configuration page lists a 64 GB option, and "
                    "NVIDIA's page says 64 GB units come only through OEM "
                    "partners. Everything in this twin, including the "
                    "200-billion and 400-billion-parameter claims, assumes "
                    "128 GB units."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb="One M.2 NVMe drive per unit. Models are tens to hundreds of gigabytes each, so it fills quickly.",
        limits="One M.2 slot, PCIe Gen4; 1, 2 or 4 TB as Dell lists them.",
        region_ids=["nvme-a", "nvme-b"],
        options=[
            CatalogOption(
                id="nvme-1tb",
                name="1 TB NVMe",
                summary="Room for a handful of large models.",
                details=(
                    "A 1 TB Gen4 drive. A single 141 GB model file is a "
                    "seventh of it, so a team that keeps several "
                    "candidates will want more."
                ),
            ),
            CatalogOption(
                id="nvme-2tb",
                name="2 TB NVMe",
                summary="Dell's default configuration.",
                details=(
                    "A 2 TB M.2 2230 Gen4 drive (Dell lists it as QLC, a "
                    "flash type that stores four bits per cell and is "
                    "slower under sustained writes). The trace's 3 GB/s "
                    "read rate is illustrative."
                ),
            ),
            CatalogOption(
                id="nvme-4tb-sed",
                name="4 TB NVMe, self-encrypting",
                summary="The largest option, with hardware encryption at rest.",
                details=(
                    "A 4 TB M.2 2242 Gen4 self-encrypting drive (SED, to "
                    "the Opal standard: the drive encrypts everything it "
                    "stores with a key that never leaves it)."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="link",
        name="Unit-to-unit link",
        blurb=(
            "The adapter that makes pairing possible. It is in every "
            "unit, whether or not a second one is ever bought."
        ),
        limits="Two QSFP ports, each capped at 200 Gb/s; Ethernet only.",
        region_ids=["nic-a", "nic-b"],
        options=[
            CatalogOption(
                id="connectx-7",
                name="NVIDIA ConnectX-7",
                summary="Two 200 Gb/s QSFP ports; one is needed to connect a second unit.",
                details=L(
                    standard=(
                        "A data center network adapter built into a desktop "
                        "box. QSFP (quad small form-factor pluggable) is the "
                        "socket type. The adapter supports RDMA (remote direct "
                        "memory access), which "
                        + term(
                            "RDMA",
                            "lets one machine place data in another's memory without "
                            "that machine's operating system handling each packet",
                        )
                        + ". NVIDIA documents that it "
                        "connects to the GB10 over two PCIe Gen5 x4 links, and "
                        "one community measurement found about 14 GB/s per "
                        "port, under the 25 GB/s that 200 Gb/s implies."
                    ),
                    novice=(
                        "This is a network adapter of the kind normally found in data "
                        "centre servers, built into a small desktop box. Its two "
                        "sockets are of a type called QSFP (quad small form-factor "
                        "pluggable). The adapter supports RDMA, remote direct memory "
                        "access. With RDMA, one machine can put data straight into "
                        "another machine's memory, and the second machine's operating "
                        "system does not have to handle every packet as it arrives. "
                        "NVIDIA's documents say the adapter is connected to the GB10 "
                        "chip by two PCIe Gen5 x4 links, the internal wiring between "
                        "the chip and the adapter. One measurement by a member of the "
                        "user community found each port moving about 14 GB a second. "
                        "That is less than the 25 GB a second that the port's rated "
                        "speed of 200 gigabits a second works out to."
                    ),
                    expert=(
                        "A data center NIC in a desktop box: two QSFP ports, RDMA. "
                        "NVIDIA documents two PCIe Gen5 x4 links to the GB10; one "
                        "community measurement found about 14 GB/s per port against the "
                        "25 GB/s that 200 Gb/s implies."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cable",
        name="Cable",
        blurb="The entire network between two units is one short copper cable.",
        limits="NVIDIA approves specific 400 to 500 mm cables; a faster cable gains nothing.",
        region_ids=["cable"],
        options=[
            CatalogOption(
                id="qsfp-dac",
                name="QSFP direct-attach cable, 50 cm",
                summary="Passive copper, port to port, sold by Dell as an option.",
                details=L(
                    standard=(
                        "A direct-attach cable (DAC: "
                        + term(
                            "direct-attach cable",
                            "a copper cable with the plugs built on, no optical "
                            "transceivers",
                        )
                        + "). NVIDIA's "
                        "stacking guide lists approved parts from Amphenol and "
                        "Luxshare and notes that each port is capped at 200 "
                        "Gb/s whatever the cable is rated for. The length is "
                        "why the two units sit side by side or stacked."
                    ),
                    novice=(
                        "A direct-attach cable, or DAC, is a copper cable with the "
                        "plugs built onto its ends. It needs no optical transceivers, "
                        "the separate parts that turn electrical signals into light. "
                        "NVIDIA's guide to connecting units lists approved cables made "
                        "by Amphenol and Luxshare. It also notes that each port is "
                        "limited to 200 gigabits a second, whatever speed the cable is "
                        "rated for. The cable is short, and that is the reason the two "
                        "units sit side by side or one on top of the other."
                    ),
                    expert=(
                        "Passive copper DAC, no transceivers. NVIDIA's stacking guide "
                        "approves Amphenol and Luxshare parts and caps each port at 200 "
                        "Gb/s regardless of cable rating. The length is why the units "
                        "sit adjacent or stacked."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="topology",
        name="Topology",
        blurb=(
            "How many units, and what joins them. This is the real "
            "decision, and one unit is often the right answer."
        ),
        limits="Dell's pairing claim covers two units. NVIDIA documents three cabled directly and four through a switch.",
        region_ids=["nic-a", "cable", "nic-b"],
        options=[
            CatalogOption(
                id="single-unit",
                name="One unit",
                summary="128 GB, one address space, no cable; the fastest way to run anything that fits.",
                details=L(
                    standard=(
                        "If the model fits in one pool, one unit runs it "
                        "faster than two would. The trace's arithmetic shows "
                        "why: splitting a model adds two cable crossings per "
                        "token and gains nothing for a single stream, because "
                        "the two halves run in turn."
                    ),
                    novice=(
                        "If a model fits in the memory of one unit, one unit runs it "
                        "faster than two would. The arithmetic in the trace shows why. "
                        "A model writes text one small piece, called a token, at a "
                        "time. When the model is split across two units, every token "
                        "has to cross the cable twice. For a single conversation "
                        "nothing is gained in return, because the two halves of the "
                        "model do not work at the same moment. One works, then the "
                        "other."
                    ),
                    expert=(
                        "A model that fits runs faster on one unit: splitting adds two "
                        "cable crossings per token and gains nothing for a single "
                        "stream, because the halves run in turn."
                    ),
                ),
            ),
            CatalogOption(
                id="pair-direct",
                name="Two units, one cable",
                summary="256 GB pooled across two address spaces, with no switch.",
                details=L(
                    standard=(
                        "The arrangement this twin draws, and the one Dell "
                        "describes as a single node. One cable joins the two "
                        "ConnectX-7 adapters directly. It holds models one "
                        "unit cannot, at a lower token rate than a model that "
                        "fits in one unit."
                    ),
                    novice=(
                        "This is the arrangement drawn in this twin, and the one Dell "
                        "describes as a single node, meaning one computer as far as the "
                        "AI software is concerned. One cable runs straight from the "
                        "ConnectX-7 network adapter in the first unit to the one in the "
                        "second. The pair can hold models that are too big for one "
                        "unit. It writes text more slowly than a single unit does with "
                        "a model small enough to fit in it."
                    ),
                    expert=(
                        "The arrangement drawn, and Dell's 'single node': one cable "
                        "between the two ConnectX-7 adapters. Holds what one unit "
                        "cannot, at a lower token rate than a model that fits in one."
                    ),
                ),
            ),
            CatalogOption(
                id="three-or-four",
                name="Three or four units",
                summary="NVIDIA documents a three-unit ring and a four-unit cluster through a switch.",
                details=L(
                    standard=(
                        "Three units can be cabled to each other directly, "
                        "using both ports on each. Four need a switch with a "
                        "200 Gb/s port per unit, at which point the zero in "
                        "this twin's hero counter no longer holds. This is "
                        "NVIDIA's documentation for DGX Spark; Dell's own "
                        "claim for this product is the pair."
                    ),
                    novice=(
                        "Three units can be connected directly to each other, with a "
                        "cable between every two of them, which uses both network ports "
                        "on each unit. Four units cannot be connected that way. They "
                        "need a network switch, a separate box that passes traffic "
                        "between them, with one port of 200 gigabits a second for each "
                        "unit. Once a switch is added, the zero shown in this twin's "
                        "main counter is no longer true. All of this comes from "
                        "NVIDIA's documents for its own version of the machine, the DGX "
                        "Spark. Dell's claim for this product covers only the pair."
                    ),
                    expert=(
                        "Three units cable directly using both ports each. Four need a "
                        "switch with a 200 Gb/s port per unit, and the hero counter's "
                        "zero no longer holds. NVIDIA's DGX Spark documentation; Dell's "
                        "own claim is the pair."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="quantization",
        name="Model precision",
        blurb=(
            "How many bits each weight is stored in. It decides whether a "
            "given parameter count fits, so every model-size claim hides "
            "an assumption about it."
        ),
        limits="Size in GB is parameters (billions) times bits per weight, divided by eight.",
        region_ids=["memory-a", "memory-b"],
        options=[
            CatalogOption(
                id="four-bit",
                name="About 4 bits per weight",
                summary="200 billion parameters is 100 GB; 400 billion is 200 GB.",
                details=L(
                    standard=(
                        "Quantization "
                        + term(
                            "quantization",
                            "stores each weight in fewer bits than it was trained "
                            "with",
                        )
                        + ", trading a little accuracy for a lot "
                        "of memory. At 4 bits, Dell's 200-billion-parameter "
                        "figure fits one 128 GB unit and its 400-billion "
                        "figure fits two. Common 4-bit file formats average a "
                        "little more than four bits, which is why the trace's "
                        "235-billion-parameter model is 141 GB."
                    ),
                    novice=(
                        "An AI model is a very large set of numbers called weights. "
                        "Quantization means storing each weight in fewer bits than were "
                        "used when the model was trained. The model loses a little "
                        "accuracy and takes up far less memory. With 4 bits for each "
                        "weight, Dell's figure of 200 billion parameters fits in one "
                        "unit with 128 GB, and its figure of 400 billion fits in two. "
                        "The usual 4-bit file formats use slightly more than four bits "
                        "for each weight on average. That is why the model in the "
                        "trace, which has 235 billion parameters, takes up 141 GB."
                    ),
                    expert=(
                        "Fewer bits per weight than trained, trading a little accuracy "
                        "for memory. At 4 bits Dell's 200B fits one 128 GB unit and "
                        "400B fits two. Common 4-bit formats average slightly more, "
                        "hence 141 GB for the trace's 235B model."
                    ),
                ),
            ),
            CatalogOption(
                id="eight-bit",
                name="8 bits per weight",
                summary="The same parameter counts need twice the memory and no longer fit.",
                details=L(
                    standard=(
                        "At 8 bits, 200 billion parameters is 200 GB, more "
                        "than one unit holds, and 400 billion is 400 GB, more "
                        "than two hold. Dell's and NVIDIA's parameter figures "
                        "do not state a precision; the arithmetic shows they "
                        "cannot mean this one."
                    ),
                    novice=(
                        "If each weight is stored in 8 bits, which is one byte, a model "
                        "with 200 billion parameters takes 200 GB. That is more than "
                        "one unit can hold. A model with 400 billion takes 400 GB, more "
                        "than two units can hold. Dell and NVIDIA give their figures as "
                        "a number of parameters and do not say how many bits each one "
                        "is stored in. The arithmetic shows that they cannot mean 8 "
                        "bits."
                    ),
                    expert=(
                        "At 8 bits, 200B is 200 GB and 400B is 400 GB: neither fits. "
                        "Dell's and NVIDIA's parameter figures state no precision; they "
                        "cannot mean this one."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="runtime",
        name="Distributed runtime",
        blurb=(
            "The software that makes two computers behave as one node. The "
            "cable only connects them; this decides what crosses it."
        ),
        limits="Nothing here is automatic: a cabled pair does not split a model until a runtime is set up to.",
        region_ids=["gpu-a", "cable", "gpu-b"],
        options=[
            CatalogOption(
                id="layer-split",
                name="Split by layer",
                summary="The first layers run in one unit, the rest in the other; activations cross per token.",
                details=L(
                    standard=(
                        "What the trace models. Each token runs through one "
                        "unit, crosses the cable as one row of activations, "
                        "and finishes in the other. Little data crosses, so "
                        "the link is nearly idle, but the units work in turn. "
                        "The llama.cpp project's RPC backend works this way "
                        "and also sends the remote unit its weights over the "
                        "network, which is the load the trace shows."
                    ),
                    novice=(
                        "This is what the trace models. An AI model is built as a stack "
                        "of layers, and data passes through them in order. Here the "
                        "first layers are kept in one unit and the rest in the other. "
                        "For each token, a small piece of text, the first unit does its "
                        "layers and sends its partial result across the cable as one "
                        "row of numbers, called activations. The second unit finishes "
                        "the job. Very little data crosses, so the cable is almost "
                        "idle. But the two units take turns and never work at the same "
                        "moment. The RPC backend of the open-source llama.cpp project "
                        "works this way. It also sends the second unit its share of the "
                        "model's weights over the network, and that is the loading step "
                        "the trace shows."
                    ),
                    expert=(
                        "What the trace models: each token runs through one unit, "
                        "crosses as one row of activations and finishes in the other. "
                        "The link is nearly idle, but the units work in turn. "
                        "llama.cpp's RPC backend does this and ships the remote unit "
                        "its weights over the network."
                    ),
                ),
            ),
            CatalogOption(
                id="tensor-parallel",
                name="Tensor parallel",
                summary="Both units work on every layer and exchange partial results many times per token.",
                details=L(
                    standard=(
                        "The approach serving engines such as vLLM use across "
                        "GPUs. Both units compute at once, so a single stream "
                        "can speed up, at the price of far more traffic across "
                        "the cable. This twin does not model it; it is listed "
                        "because it is the alternative a buyer will meet."
                    ),
                    novice=(
                        "This is the method that serving software such as vLLM uses to "
                        "spread a model over several graphics processors. Both units "
                        "work on every layer of the model at the same moment and keep "
                        "exchanging partial results. Because both are computing at "
                        "once, a single conversation can get faster. The cost is far "
                        "more traffic over the cable. This twin does not model the "
                        "method. It is listed because it is the alternative a buyer "
                        "will come across."
                    ),
                    expert=(
                        "The vLLM-style approach across GPUs: both units compute at "
                        "once, so a single stream can speed up, at far more cable "
                        "traffic. Not modelled here; listed as the alternative a buyer "
                        "will meet."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power and cooling",
        blurb="Each unit runs from a laptop-style adapter and its own fans.",
        limits="280 W adapter per unit; power is not shared across the cable.",
        region_ids=["power-a", "power-b"],
        options=[
            CatalogOption(
                id="usbc-280w",
                name="280 W USB-C adapter",
                summary="One per unit; a pair needs two wall sockets.",
                details=L(
                    standard=(
                        "Dell ships a 280 W USB-C adapter (NVIDIA's own DGX "
                        "Spark uses 240 W). StorageReview measured the GPU "
                        "alone at about 40 to 45 W in decode-heavy runs and "
                        "about 70 W at a prefill-heavy peak. The whole-unit "
                        "wattages in the trace are illustrative."
                    ),
                    novice=(
                        "Dell supplies a 280 W power adapter that plugs in through a "
                        "USB-C connector, like a large laptop charger. NVIDIA's own "
                        "version of the machine, the DGX Spark, comes with a 240 W "
                        "adapter. The review site StorageReview measured the graphics "
                        "processor alone. It drew about 40 to 45 W while mostly writing "
                        "out text, and about 70 W at its peak while mostly reading in a "
                        "long prompt. The wattages for the whole unit in the trace are "
                        "examples."
                    ),
                    expert=(
                        "280 W USB-C from Dell (DGX Spark: 240 W). StorageReview "
                        "measured the GPU alone at about 40-45 W decode-heavy and about "
                        "70 W at a prefill-heavy peak. Whole-unit wattages in the trace "
                        "are illustrative."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Software",
        blurb="The unit ships with NVIDIA's operating system and AI tools installed.",
        limits="DGX OS 7; Dell's page lists no Windows option.",
        region_ids=["cpu-a", "cpu-b"],
        options=[
            CatalogOption(
                id="dgx-os",
                name="NVIDIA DGX OS 7",
                summary="An Ubuntu-based Linux with CUDA, Docker, JupyterLab and AI Workbench preinstalled.",
                details=L(
                    standard=(
                        "The same operating system family NVIDIA's DGX "
                        "data center systems run, which is the point of "
                        "developing on it. NVIDIA's pairing playbook needs the "
                        "April 2026 release or later, and offers a guided "
                        "setup in NVIDIA Sync or a manual script."
                    ),
                    novice=(
                        "DGX OS belongs to the same family of operating systems that "
                        "NVIDIA's large DGX systems in data centres run. That is the "
                        "reason to develop on it: what works on the desk should work "
                        "the same way there. To join two units, NVIDIA's instructions "
                        "need the version released in April 2026 or a later one. They "
                        "offer two ways to do the setup. One is guided, inside an "
                        "application called NVIDIA Sync. The other is a script that the "
                        "user runs by hand."
                    ),
                    expert=(
                        "The OS family NVIDIA's data center DGX systems run. Pairing "
                        "needs the April 2026 release or later, via guided setup in "
                        "NVIDIA Sync or a manual script."
                    ),
                ),
            ),
        ],
    ),
]
