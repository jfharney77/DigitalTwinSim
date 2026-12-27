"""Component catalog for the PowerEdge XE9680 twin — backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to
GPU servers: Dell and NVIDIA vocabulary (HGX, SXM, NVSwitch, DPU, RDMA,
BOSS-N1, DLC) is spelled out on first use. Counts and wattages are
illustrative, anchored to the Dell spec sources carried in anatomy.py."""

from __future__ import annotations

from twinkit.glossary import term

from .engine import NIC_GBITS, NVLINK_GBPS_BIDIR
from .leveling import L
from .models import CatalogCategory, CatalogOption

_GPU_REGIONS = [f"gpu-g{i}" for i in range(1, 9)]
_NIC_REGIONS = [f"nic-g{i}" for i in range(1, 9)]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Chassis platform",
        blurb=(
            L(
                standard=(
                    "The same 8-GPU machine at two densities: air-cooled in 6U, or "
                    "direct liquid-cooled in 4U for denser racks, the shape "
                    "reported at Colossus."
                ),
                novice=(
                    "The same server with eight GPUs comes in two sizes. One is "
                    "cooled by air and is six rack units tall (6U). The other is "
                    "cooled by liquid piped directly to the hot chips and is four "
                    "rack units tall (4U), so more of them fit in a rack. The "
                    "smaller one is the shape reported at xAI's Colossus cluster."
                ),
                expert=(
                    "One 8-GPU machine at two densities: 6U air, or 4U DLC as "
                    "reported at Colossus."
                ),
            )
        ),
        limits="One 8-way accelerator baseboard per chassis, either way (Dell also lists AMD and Intel OAM boards for the 6U)",
        region_ids=["fan-bank-a", "fan-bank-b"],
        options=[
            CatalogOption(
                id="xe9680-air",
                name="XE9680 — 6U air-cooled",
                summary=(
                    "The standard configuration: eight SXM GPUs held at "
                    "temperature by a fan wall, in any rack with power and a "
                    "hot aisle."
                ),
                details=(
                    L(
                        standard=(
                            "Six rack units of chassis, most of it airflow path: a "
                            "front-to-back tunnel of high-static-pressure fans and "
                            "heatsinks that keeps eight ~700 W GPUs inside their "
                            "thermal envelope with no liquid anywhere. The price is "
                            "volume (6U per 8 GPUs), acoustics, and a facility that "
                            "can absorb ~11 kW of hot air per box — but the prize is "
                            "that nothing about the building has to change. Any data "
                            "center that can rack a server can rack this one, which "
                            "is precisely why the first wave of large AI clusters "
                            "was built from boxes like it."
                        ),
                        novice=(
                            "This case is six rack units tall, and most of that space is "
                            "there to let air through. It works as a tunnel from front to "
                            "back. Powerful fans push air over heatsinks, the metal fins "
                            "that draw heat off a chip. Together they keep eight GPUs of "
                            "about 700 watts each at a safe temperature with no liquid "
                            "anywhere. That has three costs. The server takes up a lot of "
                            "room, six units for eight GPUs. It is very loud. And the "
                            "building has to be able to take away about 11 kilowatts of hot "
                            "air from each one. In return, nothing about the building needs "
                            "to change. Any data center that can fit a server into a rack "
                            "can fit this one. That is exactly why the first wave of large "
                            "AI clusters was built from servers like it."
                        ),
                        expert=(
                            "6U, mostly airflow path: a front-to-back tunnel of "
                            "high-static-pressure fans and heatsinks for eight ~700 W GPUs, "
                            "no liquid. Costs: 6U per 8 GPUs, acoustics, ~11 kW of hot air "
                            "per box. Benefit: no facility change, which is why the first "
                            "large AI clusters used boxes like it."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xe9680l-dlc",
                name="XE9680L — 4U direct liquid-cooled",
                summary=(
                    "The dense variant: cold plates on GPUs and CPUs shrink "
                    "the box to 4U, so eight or more servers share a rack — "
                    "the geometry reported at Colossus."
                ),
                details=(
                    L(
                        standard=(
                            "DLC (direct liquid cooling) puts cold plates on the "
                            "eight SXM modules and both Xeons, moving most of the "
                            "heat into a coolant loop instead of the room's air. "
                            "Dropping the giant heatsinks and half the airflow path "
                            "shrinks the chassis to 4U, with the loop plumbed to a CDU "
                            "(coolant distribution unit; the IR7000 twin is that "
                            "machine's story). Dell announced the XE9680L in May "
                            "2024 for HGX B200 and H200 boards, in its IR5000 rack, "
                            "and quotes 72 to 96 GPUs per rack depending on the "
                            "cooling design (Dell's figures). The reported shape "
                            "of xAI's Colossus racks is the same idea: 4U "
                            "liquid-cooled 8-GPU HGX servers, 64 GPUs per rack, "
                            "roughly 1,500 racks in the first build. The racks "
                            "toured publicly were Supermicro's; Dell built about "
                            "half, and the Dell server model was not published."
                        ),
                        novice=(
                            "DLC stands for direct liquid cooling. It fits a cold plate, a "
                            "metal block with liquid flowing through it, on each of the "
                            "eight GPU modules and on both Xeon processors. Most of the "
                            "heat then goes into a loop of coolant and not into the air of "
                            "the room. Without the giant metal fins and half of the air "
                            "path, the case shrinks to four rack units. The loop is piped "
                            "to a machine called a CDU, a coolant distribution unit, which "
                            "the IR7000 twin is about. Dell announced the XE9680L in May "
                            "2024 for the HGX B200 and H200 GPU boards, to go in its IR5000 "
                            "rack. Dell quotes 72 to 96 GPUs in a rack, depending on how "
                            "the cooling is designed. The racks reported at xAI's Colossus "
                            "follow the same idea: liquid-cooled servers four units tall "
                            "with eight GPUs each, 64 GPUs in a rack, and roughly 1,500 "
                            "racks in the first build. The racks that were shown publicly "
                            "were made by Supermicro. Dell built about half of the cluster, "
                            "and which Dell server model it used was not published."
                        ),
                        expert=(
                            "Cold plates on the eight SXM modules and both Xeons; most heat "
                            "to a coolant loop plumbed to a CDU (IR7000 twin), chassis down "
                            "to 4U. Announced May 2024 for HGX B200 and H200 in the IR5000 "
                            "rack; Dell quotes 72 to 96 GPUs per rack. Colossus as "
                            "reported: 4U liquid-cooled 8-GPU HGX servers, 64 GPUs per "
                            "rack, roughly 1,500 racks. Toured racks were Supermicro's; "
                            "Dell built about half, model unpublished."
                        ),
                    )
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
                    "The reason the server exists: one HGX baseboard carrying eight "
                    "SXM accelerators and the NVSwitch complex that fuses them."
                ),
                novice=(
                    "This is what the server is for. It is one large circuit board, "
                    "which NVIDIA calls the HGX baseboard. It carries eight GPU "
                    "modules and the NVSwitch chips that join them into a single "
                    "group."
                ),
                expert=(
                    "One HGX baseboard: eight SXM accelerators plus the NVSwitch "
                    "complex."
                ),
            )
        ),
        limits="Eight SXM modules per baseboard; all eight identical",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="hgx-h100",
                name="NVIDIA HGX H100 (8× H100 SXM)",
                summary=(
                    "The Hopper-generation baseboard the XE9680 launched "
                    "with, and the GPU generation the first build of "
                    "Colossus was reported to run."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "Eight H100 SXM modules, each with 80 GB of HBM3 "
                                "(high-bandwidth memory — "
                                + term("HBM", "DRAM stacked directly beside the GPU die")
                                + f") and {NVLINK_GBPS_BIDIR} GB/s of NVLink into the NVSwitch complex, pooling to "
                                "640 GB across the domain. SXM is the socketed form factor: no "
                                "card edge, no power cables, just a module bolted to the "
                                "baseboard, which is what lets each GPU draw up to 700 W — "
                                "double the 350 to 400 W of the H100's PCIe-card versions."
                            )
                        ),
                        novice=(
                            "This board carries eight H100 GPU modules. Each has 80 GB of "
                            "HBM3, a very fast kind of memory. HBM stands for "
                            "high-bandwidth memory, and it is made of memory chips stacked "
                            "right beside the GPU chip. Each module also has NVLink "
                            f"connections that carry {NVLINK_GBPS_BIDIR} gigabytes per second to the "
                            "NVSwitch chips. Because the eight are joined, their memory "
                            "adds up to 640 GB that the whole group can use. The modules "
                            "are in a shape called SXM. An SXM module does not plug into a "
                            "slot and has no power cables. It is simply bolted to the "
                            "board. That is what lets each GPU use up to 700 watts, twice "
                            "the 350 to 400 watts of the H100 when it is sold as a plug-in "
                            "card."
                        ),
                        expert=(
                            f"Eight H100 SXM: 80 GB HBM3 and {NVLINK_GBPS_BIDIR} GB/s NVLink each, 640 GB "
                            "pooled. SXM is socketed, with no card edge or power cables, "
                            "which allows up to 700 W against 350 to 400 W for the "
                            "PCIe-card H100."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hgx-h200",
                name="NVIDIA HGX H200 (8× H200 SXM)",
                summary=(
                    "Same Hopper compute, nearly double the memory — the "
                    "mid-life upgrade that made bigger models fit."
                ),
                details=(
                    L(
                        standard=(
                            "The H200 keeps Hopper's arithmetic and raises each "
                            "module to 141 GB of faster HBM3e, pooling 1.1 TB "
                            "across the eight-GPU domain. Memory capacity, not "
                            "compute, decides which models fit in the box — the "
                            "same lesson the Pro Max Plus twin teaches at laptop "
                            "scale — so a drop-in baseboard swap that nearly "
                            "doubles pooled HBM extends the platform's life "
                            "without touching the host, NICs, or cooling design."
                        ),
                        novice=(
                            "The H200 computes the same way as the H100. Both belong to the "
                            "generation NVIDIA calls Hopper. What changes is the memory. "
                            "Each module now has 141 GB of a faster kind called HBM3e, and "
                            "the eight together have 1.1 terabytes. In a server like this, "
                            "the amount of memory decides which AI models will fit, and the "
                            "computing speed does not. The Pro Max Plus twin teaches the "
                            "same lesson on a laptop. So swapping this board in nearly "
                            "doubles the shared memory and gives the server a longer useful "
                            "life. The host computer, the network cards and the cooling "
                            "design all stay as they were."
                        ),
                        expert=(
                            "Hopper compute unchanged; 141 GB HBM3e per module, 1.1 TB "
                            "pooled. Memory capacity decides which models fit, so a drop-in "
                            "baseboard swap extends the platform without touching host, "
                            "NICs or cooling."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="hgx-b200",
                name="NVIDIA HGX B200 (8× Blackwell SXM)",
                summary=(
                    "The Blackwell-generation baseboard, which Dell lists "
                    "for the liquid-cooled XE9680L."
                ),
                details=(
                    L(
                        standard=(
                            "Eight Blackwell B200 modules with 180 GB of HBM3e "
                            "each — 1.4 TB pooled, 1.8 TB/s of NVLink per GPU — "
                            "at 1,000 W per module, which is why Dell's spec "
                            "sheets pair this board with the liquid-cooled "
                            "XE9680L and 3,000 W supplies. "
                            "The three baseboards tell one story: the chassis, "
                            "host, and one-NIC-per-GPU design carry across GPU "
                            "generations, and the accelerator inside is the part "
                            "that turns over fastest."
                        ),
                        novice=(
                            "This board carries eight B200 GPU modules from NVIDIA's newer "
                            "Blackwell generation. Each has 180 GB of fast HBM3e memory, "
                            "which adds up to 1.4 terabytes across the eight, and NVLink "
                            "connections that carry 1.8 terabytes per second. Each module "
                            "uses 1,000 watts. That is why Dell's spec sheets pair this "
                            "board with the liquid-cooled XE9680L and with larger, 3,000 "
                            "watt power supplies. Taken together, the three boards tell one "
                            "story. The case, the host computer and the design of one "
                            "network card per GPU stay the same from one generation of GPU "
                            "to the next. The GPU is the part that gets replaced most "
                            "often."
                        ),
                        expert=(
                            "Eight B200: 180 GB HBM3e each, 1.4 TB pooled, 1.8 TB/s NVLink "
                            "per GPU, 1,000 W per module, hence the liquid-cooled XE9680L "
                            "and 3,000 W supplies. Chassis, host and one-NIC-per-GPU carry "
                            "across generations; the accelerator turns over fastest."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nvlink",
        name="In-box scale-up (NVLink)",
        blurb=(
            L(
                standard=(
                    "What fuses eight GPUs into one domain — and why the domain "
                    "ends at the sheet metal."
                ),
                novice=(
                    "NVLink is what joins the eight GPUs into one group that can "
                    "share memory. This section also explains why that group stops "
                    "at the metal wall of the server."
                ),
                expert=(
                    "What fuses eight GPUs into one domain, and why it ends at the "
                    "chassis."
                ),
            )
        ),
        limits="One NVSwitch complex per baseboard; the domain is 8, always",
        region_ids=["nvswitch"],
        options=[
            CatalogOption(
                id="nvswitch-complex",
                name="NVSwitch complex (on-baseboard)",
                summary=(
                    "Switch silicon soldered to the HGX board: every GPU "
                    f"reads every other's memory at {NVLINK_GBPS_BIDIR} GB/s (H100/H200)."
                ),
                details=(
                    L(
                        standard=(
                            "The NVSwitch chips cross-connect all eight SXM "
                            "modules so any GPU can load or store directly against "
                            "any other's HBM — no host involvement, no copies. It "
                            "is the same kind of switch silicon the XE9712 rack fills "
                            "nine trays with, here as a strip of board: the fuse "
                            "takes seconds instead of minutes of cable training, "
                            "and the domain it makes is exactly eight, forever. "
                            "Everything larger is the fabric's job."
                        ),
                        novice=(
                            "The NVSwitch chips connect every one of the eight GPU modules "
                            "to every other. Any GPU can then read from or write to another "
                            "GPU's fast memory directly. The host computer is not involved, "
                            "and nothing has to be copied first. The XE9712 rack uses the "
                            "same kind of switch chip to fill nine trays. Here the chips "
                            "sit in a row on one board. So joining the GPUs takes seconds, "
                            "where the rack spends minutes testing its cables. And the "
                            "group that results has exactly eight GPUs and can never have "
                            "more. Anything bigger than eight has to be done by the network "
                            "outside the server."
                        ),
                        expert=(
                            "NVSwitch cross-connects all eight SXM modules for direct load "
                            "and store against each other's HBM, with no host and no "
                            "copies. Same silicon as the XE9712's nine trays, here on one "
                            "board: the fuse takes seconds, and the domain is fixed at "
                            "eight. Larger scale is the fabric's job."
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
                    "One NIC per GPU: eight private on-ramps to the fabric that "
                    "continues where NVLink stops."
                ),
                novice=(
                    "Every GPU has its own network card. That gives the server "
                    "eight private roads onto the outside network, called the "
                    "fabric, which carries on from the point where NVLink stops."
                ),
                expert=(
                    "One NIC per GPU onto the fabric that continues past NVLink."
                ),
            )
        ),
        limits="Eight GPU-paired adapters + host/management ports",
        region_ids=_NIC_REGIONS,
        options=[
            CatalogOption(
                id="connectx-400",
                name=f"8× {NIC_GBITS} GbE, one per GPU (ConnectX-7 or BlueField-3 SuperNIC)",
                summary=(
                    "The Colossus pattern: every GPU gets its own "
                    f"{NIC_GBITS} GbE port onto a Spectrum-X Ethernet fabric."
                ),
                details=(
                    L(
                        standard=(
                            "Each adapter is dedicated to one GPU and "
                            "carries its RDMA traffic (remote direct memory "
                            "access — the NIC moves data between GPU memories "
                            "without the host CPU touching it) straight onto the "
                            "data-center fabric. One NIC per GPU means all-to-all "
                            "training traffic never queues behind a shared port: "
                            f"8 × {NIC_GBITS} GbE is 3.2 Tb/s of GPU networking per "
                            "server. At Colossus the per-GPU adapters were "
                            "reported as BlueField-3 SuperNICs, with a ninth "
                            f"{NIC_GBITS} GbE ConnectX-7 for the host — the roughly "
                            "3.6 Tb/s per server in the published tour. The "
                            "SN6000 twin is the other end of these cables."
                        ),
                        novice=(
                            "Each network card serves one GPU only. It carries that GPU's "
                            "data straight onto the data center's network using RDMA, "
                            "remote direct memory access. With RDMA the card moves data "
                            "from one GPU's memory to another's, and the host processor "
                            "never handles it. During training every GPU talks to every "
                            "other. With one card for each GPU, that traffic never has to "
                            f"wait in line at a shared port. Eight cards at {NIC_GBITS} gigabits per "
                            "second give 3.2 terabits per second of GPU networking for each "
                            "server. At Colossus the cards for the GPUs were reported to be "
                            f"BlueField-3 SuperNICs, with a ninth {NIC_GBITS}-gigabit ConnectX-7 "
                            "card for the host. That ninth card is why the published tour "
                            "gives roughly 3.6 terabits per second for each server. The "
                            "SN6000 twin shows the switches at the other end of these "
                            "cables."
                        ),
                        expert=(
                            "One adapter per GPU carrying its RDMA straight to the fabric; "
                            f"no shared port for all-to-all traffic. 8 x {NIC_GBITS} GbE is 3.2 Tb/s "
                            "per server. Colossus as reported: BlueField-3 SuperNICs per "
                            "GPU plus a ninth ConnectX-7 for the host, roughly 3.6 Tb/s. "
                            "The SN6000 twin is the far end."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="bluefield-dpu",
                name="BlueField-3 DPUs (host + services)",
                summary=(
                    "NICs with their own Arm cores that offload storage, "
                    "security, and tenancy from the host."
                ),
                details=(
                    L(
                        standard=(
                            "A DPU (data processing unit) is a NIC that runs its "
                            "own software: storage access, encryption, and network "
                            "isolation execute on the adapter's Arm cores instead "
                            "of the Xeons. In multi-tenant clusters the DPU is "
                            "what keeps one customer's training job invisible to "
                            "another's while both share the same fabric. In this "
                            "option the per-GPU ports move tensors and a "
                            "host-side BlueField moves everything else."
                        ),
                        novice=(
                            "A DPU, or data processing unit, is a network card with a small "
                            "computer of its own built in. Jobs such as reaching storage, "
                            "encrypting data and keeping one network separate from another "
                            "run on the card's own Arm processor cores, and so they do not "
                            "use up the server's Xeon processors. Some clusters are shared "
                            "by several customers. There the DPU is what keeps one "
                            "customer's training job hidden from another's, even though "
                            "both use the same network. In this option the eight cards for "
                            "the GPUs carry the AI data, and one BlueField card on the host "
                            "side carries everything else."
                        ),
                        expert=(
                            "A NIC that runs its own software: storage access, encryption "
                            "and network isolation on the adapter's Arm cores, not the "
                            "Xeons. Provides tenant isolation on a shared fabric. Per-GPU "
                            "ports move tensors; a host-side BlueField moves the rest."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="infiniband-ndr",
                name="8× ConnectX-7 NDR InfiniBand option",
                summary=(
                    f"The same one-per-GPU pairing on {NIC_GBITS} Gb/s InfiniBand "
                    "for clusters standardized on IB."
                ),
                details=(
                    L(
                        standard=(
                            "The adapters speak InfiniBand as readily as Ethernet, "
                            "so sites standardized on InfiniBand — much of "
                            "academic HPC — run the "
                            "identical one-NIC-per-GPU design on IB instead of "
                            "Spectrum-X. The architectural point survives the "
                            "protocol choice: the domain is the box, and every "
                            "GPU keeps a private path past it."
                        ),
                        novice=(
                            "These network cards can use either of two kinds of network, "
                            "InfiniBand or Ethernet. Many sites chose InfiniBand long ago, "
                            "and that includes much of the high-performance computing done "
                            "at universities. Those sites run exactly the same design, one "
                            "card for each GPU, on InfiniBand and not on Spectrum-X "
                            "Ethernet. The main idea is the same whichever network is "
                            "chosen. The group of GPUs that share memory is the single "
                            "server, and every GPU keeps its own private road out of it."
                        ),
                        expert=(
                            "The adapters run InfiniBand as readily as Ethernet, so IB "
                            "sites, much of academic HPC, keep the identical "
                            "one-NIC-per-GPU design. The domain is the box; each GPU keeps "
                            "a private path past it."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="host",
        name="Host processors & memory",
        blurb=(
            L(
                standard=(
                    "Two Xeons and 32 DIMMs whose job is keeping eight "
                    "accelerators fed."
                ),
                novice=(
                    "Two Intel Xeon processors and 32 memory modules make up the "
                    "ordinary computer inside the server. Its job is to keep the "
                    "eight GPUs supplied with data."
                ),
                expert=(
                    "Two Xeons, 32 DIMMs; the feeder for eight accelerators."
                ),
            )
        ),
        limits="2 sockets, 32× DDR5 DIMM",
        region_ids=["host-cpus"],
        options=[
            CatalogOption(
                id="xeon-4th",
                name="2× Intel Xeon (4th Gen, Sapphire Rapids)",
                summary="The launch host: PCIe Gen5 lanes to every GPU, NIC, and drive.",
                details=(
                    L(
                        standard=(
                            "The XE9680 launched with dual 4th-Gen Xeon Scalable "
                            "processors. What matters here is less core count than "
                            "lanes and memory: PCIe Gen5 fans out to eight GPUs, "
                            "eight-plus NICs, and the NVMe bay, while 32 DIMM slots "
                            "of DDR5 (eight memory channels per socket, up to "
                            "4 TB) stage training batches on their way into HBM. "
                            "In an accelerator server the host spec follows the "
                            "GPU spec — it is sized to never be the bottleneck."
                        ),
                        novice=(
                            "When the XE9680 first went on sale it had two 4th-generation "
                            "Intel Xeon Scalable processors. In this server the number of "
                            "processor cores matters less than two other things. The first "
                            "is the number of fast internal connections, called PCIe Gen5 "
                            "lanes, which spread out to the eight GPUs, to eight or more "
                            "network cards and to the drive bay. The second is memory. "
                            "There are 32 slots for DDR5 modules, holding up to 4 "
                            "terabytes, where batches of training data wait on their way "
                            "into the GPUs' own memory. In a server built around GPUs, the "
                            "host is chosen to suit the GPUs. It is made large enough that "
                            "it is never the part that slows everything down."
                        ),
                        expert=(
                            "Launch host: dual 4th Gen Xeon Scalable. Lanes and memory "
                            "matter more than cores: PCIe Gen5 to eight GPUs, eight-plus "
                            "NICs and the NVMe bay; 32 DDR5 slots (eight channels per "
                            "socket, up to 4 TB) staging batches for HBM. Sized never to be "
                            "the bottleneck."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="xeon-5th",
                name="2× Intel Xeon (5th Gen, Emerald Rapids)",
                summary="The refresh host: faster DDR5 and more cache, same feeder role.",
                details=(
                    "The mid-life refresh moves to 5th-Gen Xeons with "
                    "faster DDR5 and larger caches — worth real minutes on "
                    "data-loading-bound epochs and nothing at all when the "
                    "job is HBM-bound, which is an honest summary of host "
                    "upgrades in GPU servers generally. The GPU twin's "
                    "roofline page is the same lesson drawn as a chart."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="Local storage",
        blurb=L(
            standard=(
                "NVMe cache for data on its way to HBM; boot kept off the data slots."
            ),
            novice=(
                "Fast solid-state drives inside the server hold data for a "
                "short time on its way to the GPUs' memory. The drives the "
                "server starts up from are kept separate, so they do not use up "
                "a data slot."
            ),
            expert=(
                "NVMe cache ahead of HBM; boot off the data slots."
            ),
        ),
        limits="Up to 8× 2.5-inch NVMe (or 16× E3.S) front bays + BOSS-N1 boot module",
        region_ids=["nvme-bay"],
        options=[
            CatalogOption(
                id="nvme-front",
                name="Front NVMe bay (up to 8× 2.5-inch U.2)",
                summary="Hot-swap NVMe for staging batches and landing checkpoints.",
                details=(
                    "Training data stages here on its way to the GPUs, and "
                    "checkpoints land here on their way out — and at these "
                    "GPU speeds a slow checkpoint is idle silicon, so the "
                    "bay is all NVMe. In cluster deployments the corpus "
                    "itself lives on external parallel storage (the "
                    "Exascale twin) and this bay works as cache; a "
                    "standalone box may hold whole datasets locally."
                ),
            ),
            CatalogOption(
                id="boss-n1",
                name="BOSS-N1 boot module",
                summary="Mirrored boot drives that spend no data bay on the OS.",
                details=(
                    L(
                        standard=(
                            "The BOSS-N1 (Boot Optimized Storage Solution) is a "
                            "pair of hardware-mirrored M.2 NVMe drives on a small module, "
                            "dedicated to the operating system — the same part the "
                            "R760 and VxRail twins carry. Losing a boot drive "
                            "never touches the data bay, and reimaging 12,500 "
                            "servers is a fleet operation against 12,500 identical "
                            "boot modules."
                        ),
                        novice=(
                            "BOSS-N1 stands for Boot Optimized Storage Solution. It is a "
                            "small module with two solid-state drives of the M.2 kind, "
                            "which are kept as identical copies of each other by the "
                            "hardware. They hold only the operating system, the software "
                            "the server starts up into. The R760 and VxRail twins have the "
                            "same part. If one of the two drives fails, the drives that "
                            "hold data are not affected in any way. And when a cluster of "
                            "12,500 servers needs its operating system installed afresh, "
                            "that is one job done across 12,500 identical modules."
                        ),
                        expert=(
                            "Hardware-mirrored M.2 NVMe pair dedicated to the OS, as in the "
                            "R760 and VxRail twins. A boot-drive loss never touches the "
                            "data bay; reimaging is a fleet operation over identical "
                            "modules."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=L(
            standard=(
                "Six supplies where a server normally has two, for ~11 kW per box."
            ),
            novice=(
                "This server has six power supplies where an ordinary server "
                "has two. They supply the roughly 11 kilowatts that each "
                "server draws."
            ),
            expert=(
                "Six PSUs, ~11 kW per box."
            ),
        ),
        limits="6× hot-swap PSUs",
        region_ids=["psu-bank"],
        options=[
            CatalogOption(
                id="psu-2800",
                name="6× 2,800 W hot-swap PSUs",
                summary="Six supplies, one of them spare, for a server that draws like a rack.",
                details=(
                    L(
                        standard=(
                            "Six 2,800 W Titanium supplies feed the chassis's "
                            "full-load draw (on the order of 11 kW, illustrative), "
                            "hot-swappable from the rear. Five carry that with "
                            "one spare at full performance; three give 8.4 kW, so "
                            "a lost feed means reduced performance. The arithmetic "
                            "deserves saying plainly: one XE9680 draws roughly what "
                            "an entire rack of ordinary 1U servers draws, so power "
                            "delivery and heat rejection — not floor space — are "
                            "what actually limit how many of these a building can "
                            "hold. Colossus's reported grid-plus-Megapack story "
                            "starts at a PSU bank like this one, times roughly "
                            "12,500."
                        ),
                        novice=(
                            "Six power supplies, each rated at 2,800 watts and at the top "
                            "efficiency grade, Titanium, feed the server when it is working "
                            "flat out. That is something like 11 kilowatts, an illustrative "
                            "figure. One supply can fail and the server keeps running at full "
                            "speed, and a supply can be pulled out from the back and replaced "
                            "without switching anything off. Three supplies alone give only "
                            "8.4 kilowatts, so if three are lost the server must slow down. The "
                            "arithmetic is worth saying plainly. One of these servers uses "
                            "about as much electricity as a whole rack of ordinary one-unit "
                            "servers. So the number of them a building can hold is limited "
                            "by how much power it can deliver and how much heat it can "
                            "remove, and not by floor space. The reports about Colossus "
                            "drawing on the electricity grid and on Megapack batteries "
                            "begin with a row of power supplies like this one, multiplied "
                            "by roughly 12,500."
                        ),
                        expert=(
                            "Six 2,800 W Titanium supplies for a full-load draw on the "
                            "order of 11 kW (illustrative): 5+1 at full performance, 3+3 "
                            "reduced; rear hot-swap. One XE9680 draws about what a rack of 1U "
                            "servers draws, so power delivery and heat rejection, not floor "
                            "space, set the limit. Times roughly 12,500 at Colossus."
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
                "The BMC that runs the power-on you can play, times the fleet."
            ),
            novice=(
                "The small management computer inside the server. It runs the "
                "switching-on sequence that you can play in this twin. A large "
                "cluster has one of them in every server."
            ),
            expert=(
                "The BMC behind the power-on trace, fleet-wide."
            ),
        ),
        limits="1× iDRAC9 per server; OpenManage above it",
        region_ids=["idrac"],
        options=[
            CatalogOption(
                id="idrac9",
                name="iDRAC9 Datacenter",
                summary="The always-on controller that sequences and watches the box.",
                details=(
                    L(
                        standard=(
                            "The iDRAC9 (integrated Dell Remote Access Controller — "
                            "this repo's DellIDRAC twin is its full story) wakes on "
                            "standby power, sequences the bring-up this twin "
                            "animates, and streams telemetry — temperatures, watts, "
                            "fan speeds, GPU health — without the host OS's "
                            "involvement. At fleet scale it is the product: nobody "
                            "walks to a server in a 1,500-rack hall."
                        ),
                        novice=(
                            "iDRAC9 stands for integrated Dell Remote Access Controller, "
                            "and the DellIDRAC twin in this repo tells its full story. It "
                            "is a small computer inside the server that wakes up on a "
                            "trickle of standby power. It switches the rest of the server "
                            "on in the right order, which is the sequence this twin plays. "
                            "It then sends out a steady stream of readings: temperatures, "
                            "watts, fan speeds and the health of the GPUs. It does all of "
                            "this without any help from the operating system on the main "
                            "computer. In a very large cluster it matters more than any "
                            "other feature, because nobody walks to a server in a hall with "
                            "1,500 racks."
                        ),
                        expert=(
                            "Wakes on standby power, sequences the bring-up, and streams "
                            "out-of-band telemetry (temperatures, watts, fan speeds, GPU "
                            "health). At fleet scale it is the product. See the DellIDRAC "
                            "twin."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="openmanage",
                name="OpenManage Enterprise",
                summary="Fleet console: 12,500 iDRACs as one pane and one API.",
                details=(
                    L(
                        standard=(
                            "OpenManage aggregates every iDRAC into inventory, "
                            "firmware baselines, and alerting — the difference "
                            "between managing servers and managing a fleet. Its "
                            "telemetry is also what an observability layer like "
                            "the CloudIQ twin consumes to say something useful "
                            "about 100,000 GPUs at once."
                        ),
                        novice=(
                            "OpenManage gathers every server's iDRAC into one place. From "
                            "there an operator can see a list of all the hardware, bring "
                            "every server to the same versions of its built-in software "
                            "(firmware baselines), and receive alerts. That is the "
                            "difference between looking after servers one at a time and "
                            "looking after a whole fleet. The readings it collects also "
                            "feed monitoring tools such as the one in the CloudIQ twin, "
                            "which need them to say something useful about 100,000 GPUs at "
                            "once."
                        ),
                        expert=(
                            "Aggregates every iDRAC into inventory, firmware baselines and "
                            "alerting. Its telemetry feeds an observability layer such as "
                            "the CloudIQ twin."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-integration",
        name="Rack & cluster integration",
        blurb=(
            L(
                standard=(
                    "How boxes become a machine: liquid racks, integrated delivery, "
                    "and the fabric above."
                ),
                novice=(
                    "How separate servers become one large machine. It takes racks "
                    "plumbed for liquid cooling, racks that arrive already "
                    "assembled, and the network that ties everything together."
                ),
                expert=(
                    "Liquid racks, integrated delivery and the fabric above."
                ),
            )
        ),
        limits="8 servers (64 GPUs) per liquid-cooled rack at the density reported for Colossus",
        options=[
            CatalogOption(
                id="irss",
                name="Integrated Rack Scalable Systems (IRSS)",
                summary="Racks arrive built: servers, switches, and plumbing factory-tested.",
                details=(
                    L(
                        standard=(
                            (
                                "IRSS is "
                                + term("IRSS", "Dell's factory-integration program")
                                + " — racks show up populated, cabled, leak-tested, and burned in, "
                                "so on-site work is placement, power, and fabric uplinks. "
                                "Stand-up speed is the product: Colossus's reported 122 days "
                                "(19 from first rack to first training run) and TACC Horizon's "
                                "build both lean on rack integration rather than "
                                "server-by-server assembly, and the XE9712 twin's 'the rack is "
                                "the unit of delivery' idea starts here."
                            )
                        ),
                        novice=(
                            "IRSS is Dell's programme for assembling whole racks at the "
                            "factory. The racks arrive with the servers already fitted and "
                            "cabled, the liquid cooling tested for leaks, and everything "
                            "run for a while to catch early failures. The only work left on "
                            "site is to put the rack in position and connect its power and "
                            "its network links. The point of the programme is how quickly a "
                            "cluster can be stood up. Colossus was reported to take 122 "
                            "days, with 19 days from the first rack to the first training "
                            "run. That build and the Horizon system at TACC both relied on "
                            "racks arriving assembled and not on fitting servers one at a "
                            "time. The XE9712 twin's idea that the rack is the unit of "
                            "delivery begins here."
                        ),
                        expert=(
                            "Dell's factory integration: racks arrive populated, cabled, "
                            "leak-tested and burned in; site work is placement, power and "
                            "fabric uplinks. Colossus's reported 122 days (19 to first "
                            "training run) and TACC Horizon both lean on it. Origin of the "
                            "XE9712 twin's rack-as-unit-of-delivery idea."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="colossus-rack",
                name="64-GPU liquid rack (8× 4U liquid-cooled servers)",
                summary="The reported Colossus building block: eight boxes, one loop.",
                details=(
                    L(
                        standard=(
                            "Eight 4U liquid-cooled 8-GPU servers (the XE9680L is "
                            "Dell's box of this shape) share one rack and one "
                            f"coolant loop — 64 GPUs and 64 GPU-facing {NIC_GBITS} GbE "
                            "ports per rack, times roughly 1,500 racks in the "
                            "first build, as reported from the Supermicro half "
                            "of Colossus. Note "
                            "what the rack is not: the NVLink domains inside it "
                            "stay eight GPUs each. The rack is a plumbing and "
                            "cabling unit, and the cluster exists in the fabric — "
                            "the exact opposite of the XE9712, where the rack "
                            "itself is the domain."
                        ),
                        novice=(
                            "Eight liquid-cooled servers, each four rack units tall and "
                            "each holding eight GPUs, share one rack and one loop of "
                            "coolant. The XE9680L is Dell's server of this shape. That "
                            f"makes 64 GPUs in a rack, and 64 network ports of {NIC_GBITS} gigabits "
                            "per second serving those GPUs. The first build had roughly "
                            "1,500 such racks, as reported from the half of Colossus that "
                            "Supermicro built. Notice what the rack is not. The groups of "
                            "GPUs joined by NVLink are still eight GPUs each, one group per "
                            "server. The rack is only a way of sharing pipes and organising "
                            "cables, and the cluster as a whole exists in the network. That "
                            "is the exact opposite of the XE9712, where the whole rack is "
                            "one NVLink group."
                        ),
                        expert=(
                            "Eight 4U liquid-cooled 8-GPU servers (Dell's is the XE9680L) "
                            f"on one rack and loop: 64 GPUs and 64 GPU-facing {NIC_GBITS} GbE ports, "
                            "times roughly 1,500 racks, as reported from Supermicro's half "
                            "of Colossus. NVLink domains stay at eight; the rack is a "
                            "plumbing and cabling unit, the opposite of the XE9712."
                        ),
                    )
                ),
            ),
        ],
    ),
]
