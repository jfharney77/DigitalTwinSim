"""The Pro Max with GB10 as a menu: what is fixed, what you choose, and why.

Almost everything inside one unit is fixed by the GB10 chip. The choices
are few (memory size, drive size) and then one large one: one unit or two,
and how the two are joined. Categories map to anatomy regions via
``region_ids``; ``tests/test_catalog.py`` checks every id resolves.
"""

from __future__ import annotations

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
                details=(
                    "The subject of this twin. It has been on sale since "
                    "October 2025 as the Dell Pro Max with GB10; Dell's US "
                    "store page now titles the same model Dell Pro "
                    "Precision with GB10. Dell says one unit supports models up to 200 "
                    "billion parameters and two linked units 400 billion. "
                    "Those are Dell's claims; at 4 bits per weight they "
                    "are 100 GB and 200 GB, which is what makes them fit."
                ),
            ),
            CatalogOption(
                id="promax-gb300",
                name="Dell Pro Max with GB300",
                summary="The deskside sibling: 748 GB of coherent memory in one tower.",
                details=(
                    "A different machine with a different answer to the "
                    "same problem, and the subject of the DellProMaxGB300 "
                    "twin. Its CPU memory and GPU memory are joined by "
                    "NVLink-C2C (a chip-to-chip link) into one coherent "
                    "address space, so a large model is mapped once and "
                    "nothing is split by software. Two GB10 units reach 256 "
                    "GB by cabling two computers together; the GB300 "
                    "reaches 748 GB inside one."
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
                details=(
                    "A system-on-chip (SoC: processor, graphics and "
                    "supporting logic on one piece of silicon). The CPU "
                    "side has ten Cortex-X925 performance cores and ten "
                    "Cortex-A725 efficiency cores; the GPU side is a "
                    "Blackwell-generation GPU. NVIDIA quotes up to 1 "
                    "petaFLOP at 4-bit precision and footnotes it as "
                    "theoretical, using sparsity. For large models the "
                    "number that matters more is memory bandwidth."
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
                details=(
                    "128 GB of LPDDR5X (low-power DDR5X) at up to 8,533 "
                    "MT/s, about 273 GB/s by NVIDIA's figure. NVIDIA calls "
                    "it coherent unified system memory: CPU and GPU share "
                    "it, so there is no separate graphics memory. For a "
                    "memory-bound decode, tokens per second is roughly "
                    "this bandwidth divided by the bytes a token reads."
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
                details=(
                    "A data center network adapter built into a desktop "
                    "box. QSFP (quad small form-factor pluggable) is the "
                    "socket type. The adapter supports RDMA (remote direct "
                    "memory access), which lets one machine place data in "
                    "another's memory without that machine's operating "
                    "system handling each packet. NVIDIA documents that it "
                    "connects to the GB10 over two PCIe Gen5 x4 links, and "
                    "one community measurement found about 14 GB/s per "
                    "port, under the 25 GB/s that 200 Gb/s implies."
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
                details=(
                    "A direct-attach cable (DAC: a copper cable with the "
                    "plugs built on, no optical transceivers). NVIDIA's "
                    "stacking guide lists approved parts from Amphenol and "
                    "Luxshare and notes that each port is capped at 200 "
                    "Gb/s whatever the cable is rated for. The length is "
                    "why the two units sit side by side or stacked."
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
                details=(
                    "If the model fits in one pool, one unit runs it "
                    "faster than two would. The trace's arithmetic shows "
                    "why: splitting a model adds two cable crossings per "
                    "token and gains nothing for a single stream, because "
                    "the two halves run in turn."
                ),
            ),
            CatalogOption(
                id="pair-direct",
                name="Two units, one cable",
                summary="256 GB pooled across two address spaces, with no switch.",
                details=(
                    "The arrangement this twin draws, and the one Dell "
                    "describes as a single node. One cable joins the two "
                    "ConnectX-7 adapters directly. It holds models one "
                    "unit cannot, at a lower token rate than a model that "
                    "fits in one unit."
                ),
            ),
            CatalogOption(
                id="three-or-four",
                name="Three or four units",
                summary="NVIDIA documents a three-unit ring and a four-unit cluster through a switch.",
                details=(
                    "Three units can be cabled to each other directly, "
                    "using both ports on each. Four need a switch with a "
                    "200 Gb/s port per unit, at which point the zero in "
                    "this twin's hero counter no longer holds. This is "
                    "NVIDIA's documentation for DGX Spark; Dell's own "
                    "claim for this product is the pair."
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
                details=(
                    "Quantization stores each weight in fewer bits than it "
                    "was trained with, trading a little accuracy for a lot "
                    "of memory. At 4 bits, Dell's 200-billion-parameter "
                    "figure fits one 128 GB unit and its 400-billion "
                    "figure fits two. Common 4-bit file formats average a "
                    "little more than four bits, which is why the trace's "
                    "235-billion-parameter model is 141 GB."
                ),
            ),
            CatalogOption(
                id="eight-bit",
                name="8 bits per weight",
                summary="The same parameter counts need twice the memory and no longer fit.",
                details=(
                    "At 8 bits, 200 billion parameters is 200 GB, more "
                    "than one unit holds, and 400 billion is 400 GB, more "
                    "than two hold. Dell's and NVIDIA's parameter figures "
                    "do not state a precision; the arithmetic shows they "
                    "cannot mean this one."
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
                details=(
                    "What the trace models. Each token runs through one "
                    "unit, crosses the cable as one row of activations, "
                    "and finishes in the other. Little data crosses, so "
                    "the link is nearly idle, but the units work in turn. "
                    "The llama.cpp project's RPC backend works this way "
                    "and also sends the remote unit its weights over the "
                    "network, which is the load the trace shows."
                ),
            ),
            CatalogOption(
                id="tensor-parallel",
                name="Tensor parallel",
                summary="Both units work on every layer and exchange partial results many times per token.",
                details=(
                    "The approach serving engines such as vLLM use across "
                    "GPUs. Both units compute at once, so a single stream "
                    "can speed up, at the price of far more traffic across "
                    "the cable. This twin does not model it; it is listed "
                    "because it is the alternative a buyer will meet."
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
                details=(
                    "Dell ships a 280 W USB-C adapter (NVIDIA's own DGX "
                    "Spark uses 240 W). StorageReview measured the GPU "
                    "alone at about 40 to 45 W in decode-heavy runs and "
                    "about 70 W at a prefill-heavy peak. The whole-unit "
                    "wattages in the trace are illustrative."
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
                details=(
                    "The same operating system family NVIDIA's DGX "
                    "data center systems run, which is the point of "
                    "developing on it. NVIDIA's pairing playbook needs the "
                    "April 2026 release or later, and offers a guided "
                    "setup in NVIDIA Sync or a manual script."
                ),
            ),
        ],
    ),
]
