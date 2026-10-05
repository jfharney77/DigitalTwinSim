"""Component catalog for the PowerEdge XE9785L twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
GPU servers: Dell and AMD vocabulary (OAM, UBB, Infinity Fabric, HBM, DLC,
ORv3, BOSS, RDMA) is spelled out on first use. Counts are Dell's or AMD's
where the sources in anatomy.py give them; wattages, flows and outcomes
not in those sources are illustrative."""

from __future__ import annotations

from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"nic-g{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Node platform",
        blurb=(
            "The same eight AMD GPUs at two densities: direct liquid-cooled in "
            "3 OU, or air-cooled in 10U."
        ),
        limits="One eight-GPU UBB per node, either way; the XE9785L requires an IR7000 rack",
        region_ids=["coolant-supply", "coolant-return", "fans-a", "fans-b"],
        options=[
            CatalogOption(
                id="xe9785l-dlc",
                name="XE9785L — 3 OU direct liquid-cooled",
                summary=(
                    "Cold plates on every GPU and CPU shrink the node to 3 OU "
                    "(Open Rack units) in Dell's IR7000 rack."
                ),
                details=(
                    "DLC (direct liquid cooling) puts a cold plate on each of "
                    "the eight MI355X modules and on both EPYC processors, "
                    "carrying most of the heat into the rack's coolant loop. "
                    "That is what lets each GPU run at up to 1,400 W, AMD's "
                    "maximum for the liquid-cooled part, and what shrinks the "
                    "node to a third of the air-cooled height. The node blind-"
                    "mates into the IR7000, an Open Rack v3 (ORv3) design, "
                    "picking up coolant and busbar power as it slides in. Dell "
                    "announced it in May 2025 and said it was globally "
                    "available on November 17, 2025. Rack density figures "
                    "differ by source: Dell's blog says up to 96 MI350-series "
                    "GPUs per rack, and trade coverage of the SC25 launch "
                    "reports 128."
                ),
            ),
            CatalogOption(
                id="xe9785-air",
                name="XE9785 — 10U air-cooled",
                summary=(
                    "The same GPUs and hosts cooled by fans, for halls "
                    "without facility liquid."
                ),
                details=(
                    "The XE9785 carries the same eight MI355X and two EPYC "
                    "9005 in a 10U chassis, cooled by 15 hot-swap GPU fans and "
                    "5 CPU fans and fed by twelve 3,200 W Titanium supplies "
                    "of its own (Dell's spec sheet). It goes in an ordinary "
                    "rack, with no liquid, at the cost of more than three "
                    "times the height. Dell said it would be globally "
                    "available in December 2025. The mesh and the memory "
                    "are identical; this twin draws the liquid-cooled node."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu-baseboard",
        name="GPU baseboard",
        blurb=(
            "The reason the node exists: AMD's UBB 2.0 baseboard with eight "
            "Instinct MI355X modules."
        ),
        limits="Eight OAM modules per baseboard, all identical",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="mi355x-ubb",
                name="AMD Instinct MI355X platform (8x OAM, UBB 2.0)",
                summary=(
                    "Eight CDNA 4 GPUs with 288 GB of HBM3E each, 2.3 TB in "
                    "all, at up to 1,400 W per module."
                ),
                details=(
                    "An OAM (OCP Accelerator Module) is the open standard for "
                    "socketed accelerators, and the UBB (Universal Base "
                    "Board) is the board eight of them plug into. Each "
                    "MI355X carries 288 GB of HBM3E (high-bandwidth memory "
                    "stacked beside the GPU die) at up to 8 TB/s, so the "
                    "baseboard holds 2,304 GB. AMD ships the modules as bare "
                    "dies and server makers fit qualified cold plates. AMD's "
                    "own performance claims for the generation include up to "
                    "35 times the inference throughput of the previous "
                    "Instinct generation; that is AMD's claim, not a "
                    "measurement this twin makes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="Scale-up fabric",
        blurb=(
            "How the eight GPUs reach each other: a switchless Infinity "
            "Fabric mesh. One option, because it is the architecture."
        ),
        limits="7 links per GPU, 28 per node, 153.6 GB/s each (AMD); the mesh ends at the node",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="if-full-mesh",
                name="AMD Infinity Fabric full mesh",
                summary=(
                    "Every GPU wired directly to every other: 28 links, one "
                    "hop, no switch."
                ),
                details=(
                    "Infinity Fabric is AMD's chip-to-chip interconnect. On "
                    "the MI355X platform each GPU has seven links, one to "
                    "each peer, at 153.6 GB/s bidirectional per link, "
                    "1,075.2 GB/s per GPU in all. With no switch there is "
                    "no switch silicon to buy, power, cool or wait on, and "
                    "every pair is exactly one hop apart. The trade is "
                    "per-pair bandwidth: two GPUs talking alone share one "
                    "link, a seventh of what each can move, where a "
                    "switched fabric such as NVSwitch gives any pair the "
                    "full port. The mesh reaches its full rate on "
                    "all-to-all traffic, the collective operations that "
                    "tensor-parallel training and large-model serving lean "
                    "on. It also stops at eight: a full mesh needs a link "
                    "per pair, so it does not grow into a bigger domain."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors",
        blurb="Two AMD EPYC 9005 processors: the feeder, not the star.",
        limits="Two sockets, up to 192 cores each",
        region_ids=["host-cpus"],
        options=[
            CatalogOption(
                id="epyc-9005",
                name="2x AMD EPYC 9005 Series",
                summary=(
                    "Fifth-generation EPYC with up to 192 cores per socket, "
                    "liquid-cooled like the GPUs."
                ),
                details=(
                    "The host boots the operating system, stages data from "
                    "storage into HBM, and launches work. Each GPU hangs off "
                    "it by its own PCIe Gen5 x16 link (128 GB/s per AMD's "
                    "datasheet), which is how data gets in; GPU-to-GPU "
                    "traffic never touches the host, it stays on the mesh. "
                    "An all-AMD node (EPYC plus Instinct) runs on one "
                    "vendor's software stack, ROCm, from host to GPU."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory",
        name="System memory",
        blurb="DDR5 for the host, separate from the 2.3 TB of HBM on the GPUs.",
        limits="24 DDR5 RDIMM slots, up to 6 TB",
        region_ids=["host-cpus"],
        options=[
            CatalogOption(
                id="ddr5-24",
                name="24x DDR5 RDIMM (up to 6 TB)",
                summary=(
                    "Host memory for staging, preprocessing and CPU-side "
                    "work."
                ),
                details=(
                    "RDIMMs (registered DIMMs) are the server memory sticks. "
                    "This memory is the host's, not the GPUs': models run "
                    "from HBM, and system memory holds the operating system, "
                    "data pipelines and anything staged on its way in. A "
                    "common sizing rule keeps host memory at least as large "
                    "as total GPU memory so a whole model can be staged in "
                    "one step, which here means at least about 2.3 TB."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-out",
        name="Scale-out networking",
        blurb=(
            "One NIC per GPU for the compute fabric past the node, plus "
            "separate slots for storage."
        ),
        limits="Up to 12 PCIe Gen5 x16 slots: 8 for the compute fabric, 4 for storage (Dell)",
        region_ids=_NIC_REGIONS,
        options=[
            CatalogOption(
                id="pollara-400",
                name="AMD Pensando Pollara 400 AI NIC (8x 400 GbE)",
                summary=(
                    "A 400 Gb/s Ethernet NIC per GPU, the pairing Dell "
                    "launched this family with."
                ),
                details=(
                    "Pollara 400 is AMD's AI NIC for Ethernet scale-out, "
                    "built for RDMA (remote direct memory access: moving "
                    "data between GPUs in different nodes without the host "
                    "CPU). One per GPU gives eight private on-ramps, 3.2 "
                    "Tb/s per node. Each moves about 50 GB/s each way, "
                    "roughly two thirds of one in-box Infinity Fabric link, "
                    "so the node boundary is still a steep drop. Dell pairs "
                    "the servers with its PowerSwitch AI fabric switches."
                ),
            ),
            CatalogOption(
                id="storage-nics",
                name="Storage networking (4 PCIe slots)",
                summary=(
                    "Separate NICs for reaching external storage, so data "
                    "loads never contend with GPU traffic."
                ),
                details=(
                    "Dell reserves four PCIe slots for storage networking, "
                    "apart from the eight for the compute fabric. Loading "
                    "checkpoints and datasets over their own ports keeps "
                    "that traffic off the links the GPUs use to reach each "
                    "other across nodes. The Exascale twin is one story of "
                    "what sits at the other end."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Local storage",
        blurb="Front NVMe for staging and checkpoints, plus an embedded boot module.",
        limits="16x E1.S or 8x U.2 NVMe; embedded BOSS with 2x M.2",
        region_ids=["nvme-bay"],
        options=[
            CatalogOption(
                id="e1s-16",
                name="16x E1.S NVMe (up to 122.88 TB)",
                summary="Many small, dense flash drives in the front bay.",
                details=(
                    "E1.S is a compact data-center SSD form factor (EDSFF). "
                    "Sixteen of them give parallel bandwidth for staging a "
                    "large model into 2.3 TB of HBM and for landing "
                    "checkpoints quickly, when every second of checkpoint "
                    "is idle GPUs."
                ),
            ),
            CatalogOption(
                id="u2-8",
                name="8x U.2 NVMe (up to 245.76 TB)",
                summary="Fewer, larger drives for more local capacity.",
                details=(
                    "U.2 is the familiar 2.5-inch NVMe form factor. Eight "
                    "large drives trade some parallelism for twice the "
                    "local capacity, useful when a node keeps several large "
                    "models on hand."
                ),
            ),
            CatalogOption(
                id="boss",
                name="Embedded BOSS (2x M.2, RAID 0/1)",
                summary="The operating system on its own mirrored pair.",
                details=(
                    "BOSS (Boot Optimized Storage Subsystem) keeps the OS on "
                    "two small M.2 drives, mirrored by hardware RAID, so no "
                    "front slot is spent on booting."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Liquid cooling",
        blurb=(
            "Cold plates on GPUs and CPUs, fed from the rack loop; residual "
            "fans for everything else."
        ),
        limits="PG25 coolant, up to 43 °C inlet, 2.1 L/min per GPU module recommended (AMD)",
        region_ids=["coolant-supply", "coolant-return", "fans-a", "fans-b"],
        options=[
            CatalogOption(
                id="dlc-cold-plates",
                name="Direct-to-chip cold plates",
                summary="Coolant straight onto the eight GPUs and two CPUs.",
                details=(
                    "The loop runs PG25 (water with 25% propylene glycol) "
                    "through a plate on each hot chip. AMD's datasheet caps "
                    "inlet at 43 °C, warm enough that many sites can reject "
                    "the heat without chillers. Dell lists four fans on the "
                    "GPU baseboard and eight on the host board even so, "
                    "because regulators, drives and NICs are still air-cooled."
                ),
            ),
            CatalogOption(
                id="ir7000-loop",
                name="IR7000 rack loop and CDU",
                summary=(
                    "The rack side of the loop: manifolds, quick disconnects "
                    "and a coolant distribution unit."
                ),
                details=(
                    "The node's plates are only half the loop. The IR7000 "
                    "rack carries the supply and return manifolds and the "
                    "CDU (coolant distribution unit) that exchanges heat "
                    "with facility water. The IR7000 and PhysicsCDU twins "
                    "tell that half."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb="No power supplies in the node: it clips onto the rack's busbar.",
        limits="33 kW power shelves of 6x 5,500 W AC supplies (Dell), shared across the rack",
        region_ids=["busbar"],
        options=[
            CatalogOption(
                id="power-shelf",
                name="IR7000 power shelf (6x 5,500 W, 33 kW)",
                summary=(
                    "Shared rack power converted once and bused to every "
                    "node."
                ),
                details=(
                    "Open Rack designs move power conversion out of each "
                    "server into shared shelves that feed a DC busbar. A "
                    "node here draws on the order of 14 kW at full load "
                    "(illustrative: eight GPUs at up to 1,400 W is 11.2 kW "
                    "before the host, NICs and fans), so a 33 kW shelf "
                    "covers about two nodes."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="iDRAC10 in every node, and fleet tools on top.",
        limits="One iDRAC10 per node; Redfish API, RACADM, OpenManage integrations",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac10",
                name="iDRAC10 with Redfish",
                summary=(
                    "The always-on controller that sequences power-on and "
                    "watches heat and leaks."
                ),
                details=(
                    "iDRAC10 is the BMC (baseboard management controller) of "
                    "Dell's current servers. It exposes the node through the "
                    "Redfish REST API and RACADM command line, and Dell "
                    "lists Ansible and Terraform integrations for managing "
                    "nodes as a fleet. In a liquid-cooled node it is also "
                    "the thing that notices a leak sensor first."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="Software stack",
        blurb="AMD's open GPU software, with Dell's validated designs on top.",
        limits="Ubuntu Server LTS and Red Hat Enterprise Linux listed by Dell",
        region_ids=[],
        options=[
            CatalogOption(
                id="rocm",
                name="AMD ROCm",
                summary=(
                    "AMD's open-source GPU software stack, with the RCCL "
                    "collective library that drives the mesh."
                ),
                details=(
                    "ROCm is AMD's counterpart to CUDA: drivers, compilers, "
                    "math libraries and framework support for PyTorch and "
                    "others. RCCL, its collective communication library, "
                    "is what turns the full mesh into all-reduce and "
                    "all-to-all operations, so it is where the mesh's "
                    "per-pair versus all-to-all trade is actually decided "
                    "for a given workload."
                ),
            ),
        ],
    ),
]
