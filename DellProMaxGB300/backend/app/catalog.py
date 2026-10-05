"""The Pro Max with GB300 as a menu: what is fixed, what you choose, and why.

Unlike a PowerEdge build-to-order server, most of this machine is fixed by
the superchip: the CPU, the GPU and both memories arrive as one package. The
choices that remain are around it (storage, the display card, networking,
software), plus the decision that matters most, which is whether this class
of machine is the right one at all. Categories map to anatomy regions via
``region_ids``; ``tests/test_catalog.py`` checks every id resolves.
"""

from __future__ import annotations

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
                details=(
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
            ),
            CatalogOption(
                id="promax-gb10",
                name="Dell Pro Max with GB10",
                summary="The small sibling: a compact box with 128 GB of unified memory.",
                details=(
                    "The GB10 Grace Blackwell superchip in a small desktop, "
                    "with 128 GB of memory shared by CPU and GPU. Same idea, "
                    "a sixth of the capacity: right for models up to a few "
                    "hundred billion parameters at 4-bit, and for developers "
                    "who want the software stack without a 1.6 kW circuit."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="superchip",
        name="Superchip",
        blurb=(
            "CPU and GPU on one package, joined by NVLink-C2C. Not a choice "
            "so much as the premise: everything else in the machine exists "
            "to feed, cool and connect it."
        ),
        limits="Fixed: one GB300 desktop superchip.",
        region_ids=["grace-cpu", "nvlink-c2c", "blackwell-gpu"],
        options=[
            CatalogOption(
                id="gb300-desktop",
                name="NVIDIA GB300 Grace Blackwell Ultra Desktop Superchip",
                summary="72-core Grace CPU + Blackwell Ultra GPU over a 900 GB/s coherent link.",
                details=(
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
                details=(
                    "LPDDR5X (low-power DDR5X) on SOCAMM (small outline "
                    "compression-attached memory modules), with error "
                    "correction. Its bandwidth, about 396 GB/s, is high for "
                    "a CPU and low next to HBM, and that ratio is the "
                    "single most important number for anyone placing a "
                    "model on this machine: bytes read from here each token "
                    "cost about eighteen times as much time as bytes read "
                    "from HBM."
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
                details=(
                    "HBM3e (high-bandwidth memory, DRAM dies stacked beside "
                    "the GPU). NVIDIA's March 2025 announcement quoted up "
                    "to 288 GB of HBM3e and 784 GB of coherent memory; the "
                    "shipping specification from NVIDIA and Dell is 252 GB "
                    "and 748 GB, and ServeTheHome reported the reduction. "
                    "This twin uses the shipping figures. The KV cache "
                    "(the model's running memory of a conversation) and "
                    "every-token layers belong here."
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
                details=(
                    "On a PCIe workstation the GPU sees the CPU's memory "
                    "only through explicit copies across a PCIe Gen5 x16 "
                    "slot (about 64 GB/s each way). NVLink-C2C is roughly "
                    "fourteen times faster, and, more important, coherent: "
                    "software does not copy or flush anything, it just "
                    "uses addresses. In practice the GPU's reads of CPU "
                    "memory are capped by the LPDDR5X itself (about "
                    "396 GB/s), not by the link."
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
                details=(
                    "Dell's configuration lists an RTX PRO 2000 Blackwell "
                    "Workstation Edition (16 GB GDDR7, 75 W). It is the "
                    "only GPU in the machine that sits in a PCIe slot, "
                    "which makes it a useful reminder of what the "
                    "superchip is not."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Storage",
        blurb=(
            "Where models live at rest. Its speed sets how long the map "
            "stage takes, and coherent memory cannot change that."
        ),
        limits="Up to four M.2 NVMe drives in Dell's listed configuration.",
        region_ids=["nvme", "pcie-lanes"],
        options=[
            CatalogOption(
                id="nvme-16tb",
                name="4× 4 TB M.2 NVMe (16 TB), Gen4, self-encrypting",
                summary="Room for dozens of large checkpoints; the map stage is bounded by these drives.",
                details=(
                    "Four 4 TB M.2 2280 PCIe Gen4 x4 TLC SSDs with "
                    "self-encryption, as Dell lists the configuration. A "
                    "~480 GB model takes minutes to read even from four "
                    "drives, which is why the map is the trace's longest "
                    "stage, and why keeping a model resident between "
                    "sessions is worth planning for."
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
                details=(
                    "The same class of adapter that sits beside GPUs in "
                    "AI clusters (see the SN6000 and Quantum-X800 twins), "
                    "here on a workstation. It moves datasets from shared "
                    "storage at fabric speed and can link two stations. It "
                    "carries no model traffic between this machine's own "
                    "two memories; that is NVLink-C2C's job."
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
                details=(
                    "A custom closed liquid loop; HotHardware saw an "
                    "ethylene glycol coolant on the show floor. Dell's "
                    "five-times figure is its own marketing claim and is "
                    "not measured here. For the facility-scale version of "
                    "the same problem, see the IR7000 and CDU twins."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="The ceiling that decides what counts as deskside.",
        limits="1,600 W supply; NVIDIA asks for a 20 A circuit.",
        region_ids=["psu"],
        options=[
            CatalogOption(
                id="psu-1600",
                name="1,600 W power supply",
                summary="About the most a North American 120 V outlet sustains.",
                details=(
                    "A 1.6 kW supply. NVIDIA's DGX Station specification "
                    "calls for a 20 A circuit. Plan the outlet before the "
                    "delivery: an ordinary shared office circuit will not "
                    "carry this machine at full load alongside anything "
                    "else."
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
                details=(
                    "Dell's specification lists Ubuntu Pro 24.04 LTS with "
                    "NVIDIA AI Developer Tools; HotHardware's hands-on "
                    "called the OS DGX OS, NVIDIA's Ubuntu-based "
                    "distribution. The coherent memory is only useful if "
                    "the runtime uses it: frameworks that assume a separate "
                    "GPU memory will still copy by habit, so check that "
                    "your inference engine allocates with the unified space "
                    "in mind."
                ),
            ),
            CatalogOption(
                id="openshell",
                name="NVIDIA OpenShell and NemoClaw support",
                summary="Dell's March 2026 pitch: autonomous agents running locally.",
                details=(
                    "Dell's March 2026 shipping announcement paired the "
                    "machine with NVIDIA OpenShell, an open-source runtime "
                    "for autonomous agents, and NemoClaw. The draw for "
                    "agents is the same as for any local model: data and "
                    "weights never leave the building."
                ),
            ),
        ],
    ),
]
