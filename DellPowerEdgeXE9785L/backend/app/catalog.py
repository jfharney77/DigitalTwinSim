"""Component catalog for the PowerEdge XE9785L twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
GPU servers: Dell and AMD vocabulary (OAM, UBB, Infinity Fabric, HBM, DLC,
ORv3, BOSS, RDMA) is spelled out on first use. Counts are Dell's or AMD's
where the sources in anatomy.py give them; wattages, flows and outcomes
not in those sources are illustrative."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"nic-g{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Node platform",
        blurb=(
            L(
                standard=(
                    "The same eight AMD GPUs at two densities: direct liquid-cooled in "
                    "3 OU, or air-cooled in 10U."
                ),
                novice=(
                    "The same eight AMD GPUs can be bought in two kinds "
                    "of server. One is cooled by liquid running over the "
                    "chips and is only 3 OU high. The other is cooled by "
                    "fans and is 10U high, more than three times as tall. "
                    "OU and U are the units rack height is measured in."
                ),
                expert=(
                    "Eight AMD GPUs, two densities: DLC in 3 OU or air in "
                    "10U."
                ),
            )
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
                    L(
                        standard=(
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
                        novice=(
                            "DLC means direct liquid cooling. A cold "
                            "plate, a metal block with coolant running "
                            "through it, sits on each of the eight MI355X "
                            "GPU modules and on both EPYC processors. The "
                            "plates carry most of the heat into the "
                            "rack's coolant loop. That is what lets each "
                            "GPU run at up to 1,400 W, the most AMD "
                            "allows for the liquid-cooled version of the "
                            "part. It is also what makes the server a "
                            "third as tall as the fan-cooled one. The "
                            "server slides into Dell's IR7000 rack, which "
                            "follows an open design called Open Rack v3, "
                            "or ORv3. As it slides in, it connects itself "
                            "to the coolant and to the power bar at the "
                            "back, with nobody plugging anything in. That "
                            "is what blind-mate means. Dell announced the "
                            "server in May 2025 and said it was available "
                            "worldwide on November 17, 2025. The sources "
                            "do not agree on how many GPUs fit in one "
                            "rack. Dell's blog says up to 96 GPUs of the "
                            "MI350 series, and trade press reports from "
                            "the SC25 launch say 128."
                        ),
                        expert=(
                            "Cold plates on all eight MI355X and both "
                            "EPYCs: up to 1,400 W per GPU (AMD's maximum "
                            "for the liquid-cooled part) in a third of "
                            "the air-cooled height. Blind-mates coolant "
                            "and busbar in the ORv3 IR7000. Announced May "
                            "2025, globally available November 17, 2025. "
                            "Per rack: 96 MI350-series GPUs (Dell's blog) "
                            "or 128 (trade coverage of SC25)."
                        ),
                    )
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
            L(
                standard=(
                    "The reason the node exists: AMD's UBB 2.0 baseboard with eight "
                    "Instinct MI355X modules."
                ),
                novice=(
                    "This is what the server is built around. It is a "
                    "board designed by AMD, called UBB 2.0, with eight "
                    "Instinct MI355X GPU modules plugged into it. A GPU "
                    "is the kind of chip that does the heavy arithmetic "
                    "of AI."
                ),
                expert=(
                    "AMD's UBB 2.0 with eight Instinct MI355X modules. "
                    "The point of the node."
                ),
            )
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
                    L(
                        standard=(
                            (
                                "An OAM (OCP Accelerator Module) is "
                                + term(
                                    "OAM",
                                    "the open standard for socketed "
                                    "accelerators",
                                )
                                + ", and the UBB (Universal Base Board) is "
                                "the board eight of them plug into. Each "
                                "MI355X carries 288 GB of HBM3E "
                                "(high-bandwidth memory stacked beside "
                                "the GPU die) at up to 8 TB/s, so the "
                                "baseboard holds 2,304 GB. AMD ships the "
                                "modules as bare dies and server makers "
                                "fit qualified cold plates. AMD's own "
                                "performance claims for the generation "
                                "include up to 35 times the inference "
                                "throughput of the previous Instinct "
                                "generation; that is AMD's claim, not a "
                                "measurement this twin makes."
                            )
                        ),
                        novice=(
                            "Some terms first. An OAM, or OCP Accelerator "
                            "Module, is an open standard for an AI chip "
                            "on a module that plugs into a socket. The "
                            "UBB, or Universal Base Board, is the board "
                            "that eight of those modules plug into. Each "
                            "MI355X module carries 288 GB of HBM3E. HBM "
                            "is high-bandwidth memory: memory chips "
                            "stacked up right beside the GPU chip so that "
                            "data can move between them very quickly, "
                            "here at up to 8 TB every second. Eight "
                            "modules give the board 2,304 GB of that "
                            "memory. AMD supplies the modules without any "
                            "cooler on them, and the company that builds "
                            "the server fits cold plates that have been "
                            "approved for the job. AMD also makes "
                            "performance claims for this generation, "
                            "among them up to 35 times the inference "
                            "throughput of its previous Instinct "
                            "generation. That is AMD's claim. This twin "
                            "does not measure it."
                        ),
                        expert=(
                            "Eight OAMs on a UBB. 288 GB of HBM3E per "
                            "MI355X at up to 8 TB/s, 2,304 GB per "
                            "baseboard. Modules ship as bare dies; the "
                            "server maker fits qualified cold plates. AMD "
                            "claims up to 35 times the previous Instinct "
                            "generation's inference throughput; the twin "
                            "does not measure it."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-up",
        name="Scale-up fabric",
        blurb=(
            L(
                standard=(
                    "How the eight GPUs reach each other: a switchless Infinity "
                    "Fabric mesh. One option, because it is the architecture."
                ),
                novice=(
                    "The eight GPUs have to pass data to each other all "
                    "the time. Here every GPU is wired straight to every "
                    "other one, with no switch in between. AMD calls this "
                    "wiring Infinity Fabric. There is only one choice on "
                    "this list, because the wiring is the design of the "
                    "machine and not something a buyer picks."
                ),
                expert=(
                    "GPU-to-GPU: a switchless Infinity Fabric full mesh. "
                    "One option; it is the architecture."
                ),
            )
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
                    L(
                        standard=(
                            (
                                "Infinity Fabric is "
                                + term(
                                    "Infinity Fabric",
                                    "AMD's chip-to-chip interconnect",
                                )
                                + ". On the MI355X platform each GPU has "
                                "seven links, one to each peer, at 153.6 "
                                "GB/s bidirectional per link, 1,075.2 "
                                "GB/s per GPU in all. With no switch "
                                "there is no switch silicon to buy, "
                                "power, cool or wait on, and every pair "
                                "is exactly one hop apart. The trade is "
                                "per-pair bandwidth: two GPUs talking "
                                "alone share one link, a seventh of what "
                                "each can move, where a switched fabric "
                                "such as NVSwitch gives any pair the "
                                "full port. The mesh reaches its full "
                                "rate on all-to-all traffic, the "
                                "collective operations that "
                                "tensor-parallel training and "
                                "large-model serving lean on. It also "
                                "stops at eight: a full mesh needs a "
                                "link per pair, so it does not grow into "
                                "a bigger domain."
                            )
                        ),
                        novice=(
                            "Infinity Fabric is AMD's way of connecting "
                            "one chip directly to another. In this server "
                            "each GPU has seven links, one to each of the "
                            "other seven GPUs. Count every pair and that "
                            "makes 28 links. Each link carries 153.6 GB "
                            "every second, counting both directions, so "
                            "one GPU can move 1,075.2 GB every second "
                            "over its seven links together. There is no "
                            "switch. A switch is a chip that sits in the "
                            "middle and passes data on, and here there is "
                            "none to buy, to power, to cool or to wait "
                            "for. Any two GPUs are exactly one step "
                            "apart. There is a price. When two GPUs talk "
                            "only to each other, they have just the one "
                            "link between them, a seventh of what each "
                            "could move in total. A design with a switch, "
                            "such as NVIDIA's NVSwitch, can give any pair "
                            "the full speed of a port. The mesh is at its "
                            "best when every GPU is talking to every "
                            "other GPU at once. That is exactly what "
                            "happens when one big model is spread across "
                            "all eight GPUs for training or for answering "
                            "requests. The mesh also stops at eight. A "
                            "full mesh needs one link for every pair, so "
                            "it cannot simply be made larger."
                        ),
                        expert=(
                            "Seven links per GPU, 28 in all, 153.6 GB/s "
                            "bidirectional each, 1,075.2 GB/s per GPU. No "
                            "switch silicon; every pair one hop. The "
                            "trade: an isolated pair gets one link, a "
                            "seventh of a GPU's total, where NVSwitch "
                            "gives any pair the full port. Full rate on "
                            "all-to-all collectives (tensor-parallel "
                            "training, large-model serving). Stops at "
                            "eight: a link per pair does not scale."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors",
        blurb=L(
            standard=(
                "Two AMD EPYC 9005 processors: the feeder, not the star."
            ),
            novice=(
                "Two AMD EPYC 9005 processors run the ordinary computer "
                "inside the server. Their job is to get data to the GPUs "
                "and start the work. The GPUs do the work itself."
            ),
            expert=(
                "Two EPYC 9005: they feed the GPUs."
            ),
        ),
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
        blurb=L(
            standard=(
                "DDR5 for the host, separate from the 2.3 TB of HBM on the GPUs."
            ),
            novice=(
                "This is the ordinary DDR5 memory used by the server's "
                "own processors. It is separate from the 2.3 TB of "
                "special fast memory, called HBM, that is built onto the "
                "GPUs."
            ),
            expert=(
                "Host DDR5, distinct from the GPUs' 2.3 TB of HBM."
            ),
        ),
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
                    L(
                        standard=(
                            "RDIMMs (registered DIMMs) are the server memory sticks. "
                            "This memory is the host's, not the GPUs': models run "
                            "from HBM, and system memory holds the operating system, "
                            "data pipelines and anything staged on its way in. A "
                            "common sizing rule keeps host memory at least as large "
                            "as total GPU memory so a whole model can be staged in "
                            "one step, which here means at least about 2.3 TB."
                        ),
                        novice=(
                            "RDIMMs, short for registered DIMMs, are the "
                            "memory modules used in servers. This memory "
                            "belongs to the server's ordinary processors "
                            "and not to the GPUs. An AI model runs from "
                            "the GPUs' own memory, the HBM. The ordinary "
                            "memory holds the operating system, the "
                            "programs that prepare data, and anything "
                            "waiting to be copied into the GPUs. There is "
                            "a common rule of thumb for how much to fit: "
                            "at least as much ordinary memory as the GPUs "
                            "have in total, so that a whole model can be "
                            "held ready and copied across in one go. Here "
                            "that means at least about 2.3 TB."
                        ),
                        expert=(
                            "Host RDIMMs, not GPU memory: OS, data "
                            "pipelines and staging. Common rule: host "
                            "memory at least total HBM so a model stages "
                            "in one step, here about 2.3 TB."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scale-out",
        name="Scale-out networking",
        blurb=(
            L(
                standard=(
                    "One NIC per GPU for the compute fabric past the node, plus "
                    "separate slots for storage."
                ),
                novice=(
                    "To work with GPUs in other servers, each GPU gets a "
                    "network card of its own. A network card is often "
                    "called a NIC. There are also separate slots for the "
                    "network cards that reach storage systems."
                ),
                expert=(
                    "A NIC per GPU for the compute fabric, plus separate "
                    "storage slots."
                ),
            )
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
                    L(
                        standard=(
                            (
                                "Pollara 400 is "
                                + term(
                                    "Pollara 400",
                                    "AMD's AI NIC for Ethernet scale-out",
                                )
                                + ", built for RDMA (remote direct memory "
                                "access: moving data between GPUs in "
                                "different nodes without the host CPU). "
                                "One per GPU gives eight private "
                                "on-ramps, 3.2 Tb/s per node. Each moves "
                                "about 50 GB/s each way, roughly two "
                                "thirds of one in-box Infinity Fabric "
                                "link, so the node boundary is still a "
                                "steep drop. Dell pairs the servers with "
                                "its PowerSwitch AI fabric switches."
                            )
                        ),
                        novice=(
                            "Pollara 400 is a network card from AMD made "
                            "for AI work on Ethernet, the ordinary kind "
                            "of data-center network. It is built for "
                            "RDMA, remote direct memory access, which "
                            "lets a GPU in one server send data to a GPU "
                            "in another server without the servers' main "
                            "processors handling it. With one card for "
                            "each GPU, the server has eight separate "
                            "connections to the network and 3.2 Tb/s in "
                            "total. Each card moves about 50 GB every "
                            "second in each direction. That is roughly "
                            "two thirds of what one Infinity Fabric link "
                            "inside the server carries. So data that has "
                            "to leave the server still moves much more "
                            "slowly than data that stays inside. Dell "
                            "sells these servers together with its "
                            "PowerSwitch network switches for AI."
                        ),
                        expert=(
                            "AMD's 400 Gb/s RDMA Ethernet AI NIC, one per "
                            "GPU: 3.2 Tb/s per node. About 50 GB/s each "
                            "way per NIC, roughly two thirds of one "
                            "Infinity Fabric link, so the node boundary "
                            "is still a steep drop. Paired with Dell "
                            "PowerSwitch AI fabric switches."
                        ),
                    )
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
        blurb=L(
            standard=(
                "Front NVMe for staging and checkpoints, plus an embedded boot module."
            ),
            novice=(
                "Fast solid-state drives at the front hold models on "
                "their way to the GPUs and saved copies of work in "
                "progress, called checkpoints. A small built-in module "
                "holds the operating system."
            ),
            expert=(
                "Front NVMe for staging and checkpoints; embedded boot "
                "module."
            ),
        ),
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
            L(
                standard=(
                    "Cold plates on GPUs and CPUs, fed from the rack loop; residual "
                    "fans for everything else."
                ),
                novice=(
                    "Metal plates with liquid flowing through them sit on "
                    "the GPUs and the processors and take their heat "
                    "away. The liquid comes from pipes in the rack. A few "
                    "fans cool the parts the liquid does not reach."
                ),
                expert=(
                    "Cold plates on GPUs and CPUs off the rack loop; "
                    "residual fans for the rest."
                ),
            )
        ),
        limits="PG25 coolant, up to 43 °C inlet, 2.1 L/min per GPU module recommended (AMD)",
        region_ids=["coolant-supply", "coolant-return", "fans-a", "fans-b"],
        options=[
            CatalogOption(
                id="dlc-cold-plates",
                name="Direct-to-chip cold plates",
                summary="Coolant straight onto the eight GPUs and two CPUs.",
                details=(
                    L(
                        standard=(
                            "The loop runs PG25 (water with 25% propylene glycol) "
                            "through a plate on each hot chip. AMD's datasheet caps "
                            "inlet at 43 °C, warm enough that many sites can reject "
                            "the heat without chillers. Dell lists four fans on the "
                            "GPU baseboard and eight on the host board even so, "
                            "because regulators, drives and NICs are still air-cooled."
                        ),
                        novice=(
                            "The coolant is PG25, which is water with 25% "
                            "propylene glycol added. It runs through a "
                            "metal plate fixed on top of each hot chip "
                            "and picks up the chip's heat. AMD's "
                            "datasheet says the coolant may be as warm as "
                            "43 °C when it arrives. That is warm enough "
                            "that many sites can get rid of the heat to "
                            "the outside air without chillers, the large "
                            "refrigeration machines that cost a lot to "
                            "run. Dell still lists four fans on the GPU "
                            "board and eight on the main board. The "
                            "voltage regulators, the drives and the "
                            "network cards are still cooled by air."
                        ),
                        expert=(
                            "PG25 through a plate per hot chip, inlet up "
                            "to 43 °C (AMD), warm enough for chiller-free "
                            "heat rejection at many sites. Four baseboard "
                            "and eight host fans remain for regulators, "
                            "drives and NICs."
                        ),
                    )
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
        blurb=L(
            standard=(
                "No power supplies in the node: it clips onto the rack's busbar."
            ),
            novice=(
                "The server has no power supplies of its own. It clips "
                "onto a metal bar at the back of the rack, called a "
                "busbar, and takes its power from there."
            ),
            expert=(
                "No PSUs in the node; busbar-fed."
            ),
        ),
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
                    L(
                        standard=(
                            "Open Rack designs move power conversion out of each "
                            "server into shared shelves that feed a DC busbar. A "
                            "node here draws on the order of 14 kW at full load "
                            "(illustrative: eight GPUs at up to 1,400 W is 11.2 kW "
                            "before the host, NICs and fans), so a 33 kW shelf "
                            "covers about two nodes."
                        ),
                        novice=(
                            "In an ordinary rack every server has its own "
                            "power supplies. Open Rack designs do it "
                            "differently. The supplies are taken out of "
                            "the servers and gathered into shelves that "
                            "the whole rack shares, and the shelves feed "
                            "DC power into a busbar, a metal bar that "
                            "every server clips onto. One of these "
                            "servers draws something like 14 kW at full "
                            "load. That is the twin's example figure: "
                            "eight GPUs at up to 1,400 W each come to "
                            "11.2 kW, and the processors, network cards "
                            "and fans add the rest. A shelf supplies 33 "
                            "kW, so one shelf is enough for about two "
                            "servers."
                        ),
                        expert=(
                            "ORv3: conversion in shared shelves feeding a "
                            "DC busbar. About 14 kW per node at full load "
                            "(illustrative: 11.2 kW of GPUs plus host, "
                            "NICs and fans), so a 33 kW shelf covers "
                            "about two nodes."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=L(
            standard=(
                "iDRAC10 in every node, and fleet tools on top."
            ),
            novice=(
                "Every server has an iDRAC10 in it, a small computer that "
                "looks after the server. On top of that sit the tools for "
                "managing many servers together."
            ),
            expert=(
                "iDRAC10 per node, fleet tools above it."
            ),
        ),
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
        blurb=L(
            standard=(
                "AMD's open GPU software, with Dell's validated designs on top."
            ),
            novice=(
                "AMD publishes the software that lets programs use its "
                "GPUs, and anyone can read its source code. Dell adds "
                "complete designs that it has tested."
            ),
            expert=(
                "AMD's open GPU stack plus Dell's validated designs."
            ),
        ),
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
                    L(
                        standard=(
                            (
                                "ROCm is "
                                + term(
                                    "ROCm",
                                    "AMD's counterpart to CUDA: drivers, "
                                    "compilers, math libraries and framework "
                                    "support for PyTorch and others",
                                )
                                + ". RCCL, its collective communication "
                                "library, is what turns the full mesh "
                                "into all-reduce and all-to-all "
                                "operations, so it is where the mesh's "
                                "per-pair versus all-to-all trade is "
                                "actually decided for a given workload."
                            )
                        ),
                        novice=(
                            "ROCm is the software that lets programs use "
                            "AMD's GPUs. It does the job that CUDA does "
                            "for NVIDIA's GPUs. It includes drivers, "
                            "compilers, maths libraries, and support for "
                            "the tools people write AI programs with, "
                            "such as PyTorch. One part of it, called "
                            "RCCL, handles the moments when all the GPUs "
                            "have to swap results with each other. Those "
                            "group exchanges have names like all-reduce "
                            "and all-to-all. RCCL decides how they are "
                            "carried over the direct wiring between the "
                            "GPUs. So for any given job, RCCL is where it "
                            "is settled whether the mesh shows its weak "
                            "side, one pair talking alone, or its strong "
                            "side, everyone talking at once."
                        ),
                        expert=(
                            "AMD's counterpart to CUDA: drivers, "
                            "compilers, math libraries, PyTorch and other "
                            "frameworks. RCCL maps all-reduce and "
                            "all-to-all onto the mesh, so it decides the "
                            "per-pair versus all-to-all trade for a "
                            "workload."
                        ),
                    )
                ),
            ),
        ],
    ),
]
