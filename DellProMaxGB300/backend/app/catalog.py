"""The Pro Max with GB300 as a menu: what is fixed, what you choose, and why.

Unlike a PowerEdge build-to-order server, most of this machine is fixed by
the superchip: the CPU, the GPU and both memories arrive as one package. The
choices that remain are around it (storage, the display card, networking,
software), plus the decision that matters most, which is whether this class
of machine is the right one at all. Categories map to anatomy regions via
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
            "Dell's Pro Max desktops span two Grace Blackwell machines. The "
            "choice between them is a choice of memory size, because both "
            "share the idea of CPU and GPU memory as one."
        ),
        limits="One superchip per machine; the platform fixes the memory.",
        region_ids=["address-space"],
        options=[
            CatalogOption(
                id="promax-gb300",
                name="Dell Pro Max with GB300",
                summary="Deskside tower with 748 GB of coherent memory and up to 20 PFLOPS FP4 (Dell's figure).",
                details=L(
                    standard=(
                        "The subject of this twin: the GB300 Grace Blackwell "
                        "Ultra Desktop Superchip in a tower chassis Dell derived "
                        "from its Alienware Area-51 design. Dell says it supports "
                        "models up to a trillion parameters; that is Dell's "
                        "claim, and it holds for 4-bit weights, where a "
                        "trillion parameters is roughly 500 GB. Dell announced it "
                        "at GTC in March 2025 and began shipping to select "
                        "customers in March 2026, with broader availability "
                        "later in the year."
                    ),
                    novice=(
                        "This is the machine the twin is about. At its heart is "
                        "one NVIDIA part, the GB300 Grace Blackwell Ultra Desktop "
                        "Superchip, which combines an ordinary processor and a "
                        "graphics processor for AI work. Dell puts it in a tower "
                        "case based on its Alienware Area-51 gaming design. Dell "
                        "says it can run AI models of up to a trillion "
                        "parameters, the adjustable numbers a model is made of. "
                        "That is Dell's claim. It holds when each parameter is "
                        "stored in 4 bits, where a trillion of them take up "
                        "roughly 500 GB. Dell announced the machine at NVIDIA's "
                        "GTC conference in March 2025. It began shipping to "
                        "selected customers in March 2026, with wider "
                        "availability later in the year."
                    ),
                    expert=(
                        "The GB300 Grace Blackwell Ultra Desktop Superchip in a "
                        "tower derived from the Alienware Area-51. Dell claims "
                        "models up to a trillion parameters, which holds at 4-bit "
                        "(roughly 500 GB). Announced at GTC in March 2025; "
                        "shipping to select customers from March 2026, broader "
                        "availability later that year."
                    ),
                ),
            ),
            CatalogOption(
                id="promax-gb10",
                name="Dell Pro Max with GB10",
                summary="The small sibling: a compact box with 128 GB of unified memory.",
                details=L(
                    standard=(
                        "The GB10 Grace Blackwell superchip in a small desktop, "
                        "with 128 GB of memory shared by CPU and GPU. Same idea, "
                        "a sixth of the capacity: right for models up to a few "
                        "hundred billion parameters at 4-bit, and for developers "
                        "who want the software stack without planning a 20 A "
                        "circuit."
                    ),
                    novice=(
                        "The smaller relative. It uses NVIDIA's GB10 Grace "
                        "Blackwell chip in a small desktop case, with 128 GB of "
                        "memory that its processor and graphics processor share. "
                        "The idea is the same as in the GB300, with about a sixth "
                        "of the memory. It suits AI models of up to a few hundred "
                        "billion parameters stored in 4 bits each. It also suits "
                        "developers who want the same software without needing a "
                        "20 amp circuit."
                    ),
                    expert=(
                        "GB10 superchip in a small desktop with 128 GB shared by "
                        "CPU and GPU: the same idea at a sixth of the capacity. "
                        "For models up to a few hundred billion parameters at "
                        "4-bit, and for the software stack without a 20 A "
                        "circuit."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="superchip",
        name="Superchip",
        blurb=(
            term(
                "superchip",
                "CPU and GPU on one package, joined by NVLink-C2C"
            )
            + ". Not a choice so much as the premise: everything else in the machine "
            "exists to feed, cool and connect it."
        ),
        limits="Fixed: one GB300 desktop superchip.",
        region_ids=["grace-cpu", "nvlink-c2c", "blackwell-gpu"],
        options=[
            CatalogOption(
                id="gb300-desktop",
                name="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip",
                summary="72-core Grace CPU + Blackwell Ultra GPU over a 900 GB/s coherent link.",
                details=L(
                    standard=(
                        "The Grace CPU has 72 Arm Neoverse V2 cores; the "
                        "Blackwell Ultra GPU has fifth-generation Tensor Cores "
                        "with NVFP4 (4-bit floating point) support. NVLink-C2C "
                        "(chip-to-chip) joins them at 900 GB/s with hardware "
                        "cache coherence, which is what lets the GPU address "
                        "the CPU's memory with ordinary loads. The same "
                        "CPU-GPU pairing, many times over, is the building "
                        "block of the rack-scale GB300 NVL72 systems (see the "
                        "XE9712 twin), so code developed here moves to the "
                        "data center without changing architecture."
                    ),
                    novice=(
                        "The superchip is two processors built to work as one. "
                        "The Grace CPU is the general-purpose one, with 72 cores "
                        "of a design called Arm Neoverse V2. The Blackwell Ultra "
                        "GPU is the one that does the heavy arithmetic of AI, and "
                        "it can calculate with numbers stored in just 4 bits, a "
                        "format NVIDIA calls NVFP4. A link named NVLink-C2C, "
                        "short for chip-to-chip, joins them and carries 900 GB "
                        "every second. The link also keeps both chips' view of "
                        "memory in agreement automatically. That is what lets the "
                        "GPU read the CPU's memory as simply as it reads its own. "
                        "The same pairing of CPU and GPU, repeated many times, is "
                        "what the rack-sized GB300 NVL72 systems are built from "
                        "(see the XE9712 twin). So software written on this desk "
                        "moves to a data centre without having to be redesigned."
                    ),
                    expert=(
                        "72-core Grace (Arm Neoverse V2) plus Blackwell Ultra "
                        "with fifth-generation Tensor Cores and NVFP4, joined by "
                        "NVLink-C2C at 900 GB/s with hardware cache coherence, so "
                        "the GPU addresses CPU memory with ordinary loads. The "
                        "same pairing is the building block of GB300 NVL72 (see "
                        "XE9712)."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cpu-memory",
        name="CPU memory (LPDDR5X)",
        blurb=(
            "The big pool. It holds the OS and applications and, on this "
            "machine, any share of a model that does not fit in HBM."
        ),
        limits="496 GB as shipped; soldered-style SOCAMM modules, not DIMMs.",
        region_ids=["lpddr5x"],
        options=[
            CatalogOption(
                id="lpddr5x-496",
                name="496 GB LPDDR5X, ECC, SOCAMM",
                summary="About 396 GB/s: large, low-power, and roughly an eighteenth of HBM's bandwidth.",
                details=L(
                    standard=(
                        "LPDDR5X (low-power DDR5X) on SOCAMM ("
                        + term(
                            "SOCAMM",
                            "small outline compression-attached memory modules"
                        )
                        + "), with error correction. Its bandwidth, about 396 GB/s, "
                        "is high for a CPU and low next to HBM, and that ratio is "
                        "the single most important number for anyone placing a "
                        "model on this machine: bytes read from here each token "
                        "cost about eighteen times as much time as bytes read from "
                        "HBM."
                    ),
                    novice=(
                        "This is the large pool of memory, the one attached to "
                        "the CPU. It is a low-power type called LPDDR5X, fitted "
                        "on small modules called SOCAMM, and it can detect and "
                        "correct its own errors. It can deliver about 396 GB of "
                        "data every second. For memory attached to a CPU that is "
                        "fast. Next to the GPU's own memory it is slow. That "
                        "comparison is the most important number for anyone "
                        "deciding where the parts of a model should go on this "
                        "machine. Each time the model produces a token, a piece "
                        "of a word, any data it reads from this pool takes about "
                        "eighteen times as long as the same amount read from the "
                        "GPU's memory."
                    ),
                    expert=(
                        "LPDDR5X on SOCAMM with ECC, about 396 GB/s: high for a "
                        "CPU, low beside HBM. The ratio is the placement number: "
                        "bytes read here per token cost about eighteen times the "
                        "time of bytes from HBM."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-memory",
        name="GPU memory (HBM3e)",
        blurb=(
            "The fast pool, and the scarce one. What lives here is what "
            "the machine reads quickly."
        ),
        limits="252 GB as shipped (announced as up to 288 GB).",
        region_ids=["hbm3e"],
        options=[
            CatalogOption(
                id="hbm3e-252",
                name="252 GB HBM3e",
                summary="About 7.1 TB/s, stacked on the GPU package.",
                details=L(
                    standard=(
                        "HBM3e (high-bandwidth memory, DRAM dies stacked beside "
                        "the GPU). NVIDIA's March 2025 announcement quoted up to "
                        "288 GB of HBM3e and 784 GB of coherent memory; the "
                        "shipping specification from NVIDIA and Dell is 252 GB and "
                        "748 GB, and ServeTheHome reported the reduction. This "
                        "twin uses the shipping figures. The KV cache ("
                        + "the model's running memory of a conversation"
                        + ") and every-token layers belong here."
                    ),
                    novice=(
                        "This is the fast pool of memory, the one that belongs to "
                        "the GPU. It is a type called HBM3e, made of memory chips "
                        "stacked on top of one another right beside the GPU. The "
                        "figures for it changed between announcement and "
                        "delivery. In March 2025 NVIDIA quoted up to 288 GB of "
                        "this memory and 784 GB for the two pools combined. The "
                        "specification that NVIDIA and Dell actually ship is 252 "
                        "GB and 748 GB, and the website ServeTheHome reported the "
                        "reduction. This twin uses the shipping figures. Two "
                        "things belong here: the model's running memory of the "
                        "conversation so far, called the KV cache, and the layers "
                        "of the model that are used for every single token."
                    ),
                    expert=(
                        "HBM3e. NVIDIA's March 2025 announcement quoted up to 288 "
                        "GB and 784 GB coherent; the shipping specification is "
                        "252 GB and 748 GB, as ServeTheHome reported, and the "
                        "twin uses those. Home for the KV cache and every-token "
                        "layers."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="interconnect",
        name="CPU-GPU interconnect",
        blurb=(
            "The part that makes two memories one. Worth understanding even "
            "though there is nothing to choose."
        ),
        limits="Fixed: NVLink-C2C, 900 GB/s, coherent.",
        region_ids=["nvlink-c2c", "address-space"],
        options=[
            CatalogOption(
                id="nvlink-c2c",
                name="NVLink-C2C",
                summary="900 GB/s, cache-coherent, replacing the PCIe hop between CPU and GPU memory.",
                details=L(
                    standard=(
                        "On a PCIe workstation the GPU sees the CPU's memory "
                        "only through explicit copies across a PCIe Gen5 x16 "
                        "slot (about 64 GB/s each way). NVLink-C2C is roughly "
                        "fourteen times faster, and, more important, coherent: "
                        "software does not copy or flush anything, it just "
                        "uses addresses. In practice the GPU's reads of CPU "
                        "memory are capped by the LPDDR5X itself (about "
                        "396 GB/s), not by the link."
                    ),
                    novice=(
                        "In an ordinary workstation the graphics processor is a "
                        "card in a slot. It can only get at the main memory by "
                        "having data copied to it across that slot, at about 64 "
                        "GB per second in each direction. The link in this "
                        "machine, NVLink-C2C, is roughly fourteen times faster. "
                        "More important, it is coherent. That means the two chips "
                        "always agree about what is in memory, so software does "
                        "not have to copy anything or tell either chip to catch "
                        "up. It just uses the address of the data it wants. In "
                        "practice the link is not what limits the GPU when it "
                        "reads the CPU's memory. The limit is that memory itself, "
                        "at about 396 GB per second."
                    ),
                    expert=(
                        "A PCIe GPU reaches CPU memory only by explicit copies "
                        "over Gen5 x16 (about 64 GB/s each way). NVLink-C2C is "
                        "roughly fourteen times faster and coherent: no copies or "
                        "flushes, just addresses. GPU reads of CPU memory are "
                        "capped by the LPDDR5X (about 396 GB/s), not the link."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="display",
        name="Display graphics",
        blurb=(
            "A small PCIe card for the monitors, so the AI GPU is left to "
            "the AI work."
        ),
        limits="One PCIe display card in Dell's listed configuration.",
        region_ids=["display-gpu", "pcie-lanes"],
        options=[
            CatalogOption(
                id="rtx-pro-2000",
                name="NVIDIA RTX PRO 2000 Blackwell, 16 GB GDDR7",
                summary="A 75 W workstation card driving the displays.",
                details=L(
                    standard=(
                        "Dell's configuration lists an RTX PRO 2000 Blackwell "
                        "Workstation Edition (16 GB GDDR7, 75 W). It is the "
                        "only GPU in the machine that sits in a PCIe slot, "
                        "which makes it a useful reminder of what the "
                        "superchip is not."
                    ),
                    novice=(
                        "The machine also contains an ordinary graphics card to "
                        "drive the monitors, so the big AI processor is left free "
                        "for AI work. Dell's configuration lists an RTX PRO 2000 "
                        "Blackwell Workstation Edition, with 16 GB of its own "
                        "memory and a power draw of 75 W. It is the only graphics "
                        "processor in the machine that plugs into a standard PCIe "
                        "card slot. That makes it a handy reminder of what the "
                        "superchip is not."
                    ),
                    expert=(
                        "RTX PRO 2000 Blackwell Workstation Edition (16 GB GDDR7, "
                        "75 W) for display. The only GPU here in a PCIe slot, a "
                        "reminder of what the superchip is not."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb=(
            "Where models live at rest. The drives set the fastest a model "
            "can load; how the software reads the file decides how close a "
            "load gets to that, and coherent memory changes neither."
        ),
        limits="Up to four M.2 NVMe drives in Dell's listed configuration.",
        region_ids=["nvme", "pcie-lanes"],
        options=[
            CatalogOption(
                id="nvme-16tb",
                name="4× 4 TB M.2 NVMe (16 TB), Gen5, self-encrypting",
                summary="Room for dozens of large checkpoints; the loader, not these drives, sets the trace's 240-second load.",
                details=L(
                    standard=(
                        "Four 4 TB M.2 2280 PCIe Gen5 x4 TLC SSDs with "
                        "self-encryption, as Dell lists the configuration, "
                        "with the first two mirrored (RAID 1) and the other "
                        "two on their own. The trace reads a ~480 GB model in "
                        "240 seconds, which is 2 GB/s: the pace of a loader "
                        "that pages the file in, not of the drives. On this "
                        "twin's estimate one drive streams about 12 GB/s, so "
                        "a loader that reads in parallel takes well under a "
                        "minute. The load panel on the main page works it "
                        "through. Keeping a model resident between sessions "
                        "is still worth planning for."
                    ),
                    novice=(
                        "The machine's long-term storage is four solid-state "
                        "drives of 4 TB each, which encrypt what they hold. That "
                        "is the configuration as Dell lists it. Two of the four "
                        "hold the same data, so one can fail safely, and the "
                        "other two work alone. Models are kept here when they "
                        "are not in use. In this twin's walk-through, loading a "
                        "model of around 480 GB takes four minutes. The drives "
                        "are not the reason. The loading program in the "
                        "walk-through asks for the file one small piece at a "
                        "time. We estimate that a program asking for many "
                        "pieces at once would finish in under a minute. The "
                        "load panel on the main page shows the sums. It is "
                        "still worth planning to keep a model loaded in memory "
                        "from one working session to the next."
                    ),
                    expert=(
                        "Four 4 TB M.2 2280 PCIe Gen5 x4 TLC self-encrypting "
                        "SSDs, per Dell's configuration: RAID 1 on two, no RAID "
                        "on two. The trace's 240 s for ~480 GB is 2 GB/s, an "
                        "mmap fault rate; parallel reads from one drive "
                        "(estimated 12 GB/s) take about 42 s. See the load "
                        "panel."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="networking",
        name="Networking",
        blurb=(
            "Data-center networking on a desk, for pulling datasets fast "
            "or linking two machines."
        ),
        limits="ConnectX-8 SuperNIC plus 10 GbE and 1 GbE RJ45 ports.",
        region_ids=["supernic", "pcie-lanes"],
        options=[
            CatalogOption(
                id="connectx-8",
                name="NVIDIA ConnectX-8 SuperNIC",
                summary="Two QSFP112 ports at 400 Gb/s, up to 800 Gb/s total.",
                details=L(
                    standard=(
                        "The same class of adapter that sits beside GPUs in "
                        "AI clusters (see the SN6000 and Quantum-X800 twins), "
                        "here on a workstation. It moves datasets from shared "
                        "storage at fabric speed and can link two stations. It "
                        "carries no model traffic between this machine's own "
                        "two memories; that is NVLink-C2C's job."
                    ),
                    novice=(
                        "This is a network card of the kind normally found next "
                        "to the graphics processors in large AI installations "
                        "(see the SN6000 and Quantum-X800 twins). Here it is in a "
                        "machine that sits by a desk. It can fetch large sets of "
                        "data from shared storage at the speeds a data centre "
                        "network runs at, and it can connect two of these "
                        "machines to each other. It plays no part in moving a "
                        "model between this machine's own two pools of memory. "
                        "That is the job of NVLink-C2C."
                    ),
                    expert=(
                        "The adapter class used beside GPUs in AI clusters (see "
                        "SN6000 and Quantum-X800), on a workstation: datasets at "
                        "fabric speed, or two stations linked. Carries no traffic "
                        "between this machine's two memories; that is NVLink-C2C."
                    ),
                ),
            ),
            CatalogOption(
                id="rj45",
                name="10 GbE and 1 GbE RJ45",
                summary="Ordinary office networking beside the fabric ports.",
                details=(
                    "Two conventional Ethernet jacks for the office network "
                    "and management, so the 400 Gb/s ports can be reserved "
                    "for the fabric."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb="A custom liquid loop, because 1.6 kW under a desk has to go somewhere quietly.",
        limits="Fixed: Dell MaxCool.",
        region_ids=["maxcool"],
        options=[
            CatalogOption(
                id="maxcool",
                name="Dell MaxCool liquid cooling",
                summary="Dell says it removes heat up to five times more efficiently (Dell's claim).",
                details=L(
                    standard=(
                        "A custom closed liquid loop; HotHardware saw an "
                        "ethylene glycol coolant on the show floor. Dell's "
                        "five-times figure is its own marketing claim and is "
                        "not measured here. For the facility-scale version of "
                        "the same problem, see the IR7000 and CDU twins."
                    ),
                    novice=(
                        "The machine is cooled by liquid, not just by fans. The "
                        "liquid goes round a sealed loop made specially for this "
                        "machine. A reporter from the website HotHardware saw a "
                        "coolant of the ethylene glycol type when the machine was "
                        "on show. Dell says the system removes heat up to five "
                        "times more efficiently. That figure is Dell's own "
                        "marketing claim, and this twin does not measure it. For "
                        "the same problem at the scale of a whole building, see "
                        "the IR7000 and CDU twins."
                    ),
                    expert=(
                        "Custom closed loop; HotHardware saw ethylene glycol "
                        "coolant on the show floor. The five-times figure is "
                        "Dell's marketing claim, not measured here. "
                        "Facility-scale version: the IR7000 and CDU twins."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="The ceiling that decides what counts as deskside.",
        limits="1,600 W supply output; NVIDIA asks for a 20 A circuit.",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="psu-1600",
                name="1,600 W power supply",
                summary="1,600 W delivered inside the case, about 1,740 W from the wall.",
                details=L(
                    standard=(
                        "A 1.6 kW supply. That is its output; at that load it "
                        "takes about 1,740 W from the wall (at an estimated 92% "
                        "efficiency), more than the 1,440 W a 15 A, 120 V "
                        "circuit carries continuously. NVIDIA's DGX Station "
                        "specification calls for a 20 A circuit, good for "
                        "1,920 W. Plan the outlet before the delivery, and "
                        "count what else shares the breaker."
                    ),
                    novice=(
                        "The power supply is rated at 1.6 kW, which is a great "
                        "deal for something beside a desk. That is what it "
                        "hands to the parts inside; it takes more than that "
                        "from the wall. NVIDIA's specification for this class "
                        "of machine, DGX Station, calls for an electrical "
                        "circuit rated at 20 amps, bigger than the common 15 "
                        "amp kind in North America. Sort out the wall socket "
                        "before the machine is delivered, and check what else "
                        "is plugged into the same circuit."
                    ),
                    expert=(
                        "1.6 kW output, about 1,739 W from the wall at an "
                        "estimated 92%: over a 15 A circuit's 1,440 W "
                        "continuous. NVIDIA's DGX Station specification calls "
                        "for 20 A (1,920 W); count what else shares it."
                    ),
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Software",
        blurb=(
            "An NVIDIA AI developer stack on Ubuntu, the same one the data "
            "center runs."
        ),
        limits="Preinstalled; Dell's listed OS is Ubuntu Pro 24.04 LTS.",
        region_ids=[],
        options=[
            CatalogOption(
                id="ubuntu-nvidia-ai",
                name="Ubuntu Pro 24.04 LTS with NVIDIA AI Developer Tools",
                summary="CUDA, the NVIDIA AI software stack and the drivers that expose the coherent space.",
                details=L(
                    standard=(
                        "Dell's specification lists Ubuntu Pro 24.04 LTS with "
                        "NVIDIA AI Developer Tools; HotHardware's hands-on "
                        "called the OS DGX OS, NVIDIA's Ubuntu-based "
                        "distribution. The coherent memory is only useful if "
                        "the runtime uses it: frameworks that assume a separate "
                        "GPU memory will still copy by habit, so check that "
                        "your inference engine allocates with the unified space "
                        "in mind."
                    ),
                    novice=(
                        "Dell's specification lists the operating system as "
                        "Ubuntu Pro 24.04 LTS, a version of Linux, together with "
                        "NVIDIA's tools for AI developers. HotHardware's hands-on "
                        "report called the operating system DGX OS, which is "
                        "NVIDIA's own edition of Ubuntu. A warning goes with the "
                        "software. The shared memory only helps if the program "
                        "running the model actually uses it. Many AI programs "
                        "were written for machines where the graphics processor "
                        "has separate memory, and they will go on copying data "
                        "across out of habit. Check that the program you use to "
                        "run models sets aside its memory with the single shared "
                        "space in mind."
                    ),
                    expert=(
                        "Ubuntu Pro 24.04 LTS with NVIDIA AI Developer Tools per "
                        "Dell; HotHardware called the OS DGX OS. Coherent memory "
                        "helps only if the runtime uses it: frameworks assuming "
                        "separate GPU memory still copy by habit, so check that "
                        "the inference engine allocates for the unified space."
                    ),
                ),
            ),
            CatalogOption(
                id="openshell",
                name="NVIDIA OpenShell and NemoClaw support",
                summary="Dell's March 2026 pitch: autonomous agents running locally.",
                details=L(
                    standard=(
                        "Dell's March 2026 shipping announcement paired the "
                        "machine with NVIDIA OpenShell, an open-source runtime "
                        "for autonomous agents, and NemoClaw. The draw for "
                        "agents is the same as for any local model: data and "
                        "weights never leave the building."
                    ),
                    novice=(
                        "An agent is an AI program that carries out tasks on its "
                        "own over many steps. When Dell announced in March 2026 "
                        "that the machine was shipping, it presented it together "
                        "with NVIDIA OpenShell, free and open software for "
                        "running such agents, and with NemoClaw. The attraction "
                        "for agents is the same as for running any model on your "
                        "own machine. The data, and the model itself, never leave "
                        "the building."
                    ),
                    expert=(
                        "The March 2026 shipping announcement paired the machine "
                        "with NVIDIA OpenShell, an open-source agent runtime, and "
                        "NemoClaw. Same draw as any local model: data and weights "
                        "stay on site."
                    ),
                ),
            ),
        ],
    ),
]
