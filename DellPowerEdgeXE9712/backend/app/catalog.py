"""Component catalog: what an XE9712 rack is built from, as data.

Same pattern as the other twins: categories map onto rack regions via
``region_ids`` (ids from anatomy.py; an empty list means the item is not a
physical part of this rack — software, external storage, services). Written
for a technically skilled reader new to rack-scale AI; Dell and NVIDIA
jargon (superchip, NVLink, CDU, DPU, IRSS, ...) is spelled out on first use.
Counts and speeds are illustrative, anchored to Dell's and NVIDIA's public
product pages.
"""

from __future__ import annotations

from twinkit.glossary import term
from .models import CatalogCategory, CatalogOption
from .feeds import LOAD_WATTS, SHELF_WATTS, evaluate
from .leveling import L

_TRAY_REGIONS = [f"{p}-t{i}" for i in (1, 2, 3, 4) for p in ("gpu", "cpu", "nic")]
_GPU_REGIONS = [f"gpu-t{i}" for i in (1, 2, 3, 4)]
_CPU_REGIONS = [f"cpu-t{i}" for i in (1, 2, 3, 4)]
_NIC_REGIONS = [f"nic-t{i}" for i in (1, 2, 3, 4)]

# The catalog's derate figures come from feeds.py, never retyped (TI-080).
_LOAD_KW = f"{LOAD_WATTS / 1000:g}"
_EIGHT_KW = f"{evaluate('feed', shelves=8).usable_watts / 1000:g}"
_SIX = evaluate("feed", shelves=6)
_SIX_KW = f"{_SIX.usable_watts / 1000:g}"
_SIX_PCT = f"{100 - 100 * _SIX.shed_share:g}"

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="platform",
        name="Rack platform",
        blurb=(
            "The XE9712 is bought as a whole rack, not tray by tray. You "
            "choose which NVIDIA rack-scale generation the rack is built "
            "around; everything else — tray count, switch trays, power "
            "shelves, cabling — follows from that choice."
        ),
        limits="One integrated rack; an AI factory is many racks side by side",
        region_ids=[],
        options=[
            CatalogOption(
                id="plat-gb200",
                name="XE9712 · NVIDIA GB200 NVL72",
                summary="72 Blackwell GPUs + 36 Grace CPUs fused into one NVLink domain.",
                details=(
                    L(
                        standard=(
                            (
                                "The launch configuration, announced at the OCP Global Summit "
                                "in October 2024; that December Dell said CoreWeave would be "
                                "the first customer to receive these racks. 18 compute trays "
                                "each carry two GB200 superchips (a superchip is "
                                + term("superchip (GB200)", "one Grace CPU joined to two Blackwell GPUs on a single board")
                                + "), and 9 NVLink switch trays fuse all 72 GPUs into one "
                                "domain with up to 13.4 TB of pooled HBM3e memory. NVIDIA's "
                                "headline claim: up to 30× faster real-time inference on "
                                "trillion-parameter models than the same number of H100 GPUs, "
                                "because the model lives inside one rack-wide NVLink domain "
                                "instead of hopping between servers."
                            )
                        ),
                        novice=(
                            "This is the version the rack launched with. It was announced "
                            "at the OCP Global Summit in October 2024, and that December "
                            "Dell said CoreWeave would be the first customer to receive "
                            "these racks. The rack holds 18 compute trays. Each tray "
                            "carries two GB200 superchips, and a superchip is one Grace "
                            "processor (CPU) joined to two Blackwell graphics processors "
                            "(GPUs) on a single board. That makes 72 GPUs. Nine more trays "
                            "hold NVLink switches. NVLink is NVIDIA's very fast connection "
                            "between GPUs, and these switches join all 72 into one group, "
                            "called a domain, that works as a unit. Together the GPUs share "
                            "up to 13.4 terabytes of HBM3e, the fast stacked memory "
                            "attached to each GPU. NVIDIA's headline claim is that the rack "
                            "runs trillion-parameter AI models up to 30 times faster, when "
                            "answering in real time, than the same number of its older "
                            "H100 GPUs. The reason given is that the whole model sits "
                            "inside one rack-wide domain and does not have to hop between "
                            "separate servers."
                        ),
                        expert=(
                            "Launch configuration, announced at OCP Global Summit, October "
                            "2024; CoreWeave named first customer that December. 18 compute "
                            "trays of two GB200 superchips (one Grace, two Blackwell) and "
                            "9 NVLink switch trays: one 72-GPU domain with up to 13.4 TB of "
                            "pooled HBM3e. NVIDIA claims up to 30× real-time "
                            "trillion-parameter inference versus the same number of H100s."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="plat-gb300",
                name="XE9712 · NVIDIA GB300 NVL72",
                summary="The Blackwell Ultra refresh — more HBM, more inference throughput.",
                details=(
                    L(
                        standard=(
                            "The same rack architecture rebuilt around GB300 "
                            "(Blackwell Ultra) superchips, the configuration Dell's "
                            "current XE9712 spec sheet describes: 288 GB of HBM3e per "
                            "GPU (about 20 TB per rack) and, by NVIDIA's figures, 1.5× "
                            "the dense FP4 compute of the Blackwell GPUs in GB200 "
                            "NVL72, aimed at reasoning models that spend far more "
                            "compute per query at inference time. Because the rack, "
                            "busbar, liquid loop, and NVLink cartridge are the "
                            "platform, the generation is a tray-and-switch change, "
                            "not a new data-center design."
                        ),
                        novice=(
                            "This is the same rack design rebuilt around a newer part, the "
                            "GB300 superchip, whose GPU is called Blackwell Ultra. It is "
                            "the version Dell's current XE9712 spec sheet describes. Each "
                            "GPU has 288 gigabytes of HBM3e, its fast attached memory, "
                            "which comes to about 20 terabytes for the rack. By NVIDIA's "
                            "figures it has one and a half times the computing power of the "
                            "Blackwell GPUs in the GB200 version for dense FP4 work, a "
                            "compact number format used to run AI models quickly. It is "
                            "aimed at reasoning models, which do far more computing for "
                            "each question at the moment they answer. The rack, the power "
                            "bar (busbar), the liquid cooling and the bundle of NVLink "
                            "cables are the lasting platform. So moving to the new "
                            "generation means changing trays and switches. It does not mean "
                            "designing a new data center."
                        ),
                        expert=(
                            "The same rack around GB300 (Blackwell Ultra), as in Dell's "
                            "current spec sheet: 288 GB HBM3e per GPU (about 20 TB per "
                            "rack) and, per NVIDIA, 1.5× the dense FP4 compute of GB200 "
                            "NVL72's GPUs, for reasoning inference. Rack, busbar, loop and "
                            "cartridge are the platform; the generation is a "
                            "tray-and-switch change."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="tray",
        name="Compute trays",
        blurb=(
            "The repeating building block: a slim liquid-cooled tray holding "
            "two superchips. Eighteen of them fill the rack, and they are "
            "deliberately identical — the fabric, not the tray, is what "
            "makes the rack more than 18 servers."
        ),
        limits="18 trays per rack · 2 superchips (2 CPUs + 4 GPUs) per tray",
        region_ids=_TRAY_REGIONS,
        options=[
            CatalogOption(
                id="tray-gb200",
                name="GB200 compute tray",
                summary="Two Grace-Blackwell superchips on cold plates, fed from the busbar.",
                details=(
                    L(
                        standard=(
                            "Each tray is a complete liquid-cooled computer: two "
                            "Grace CPUs, four Blackwell GPUs, LPDDR5X and HBM3e "
                            "memory, NVLink-C2C links between CPU and GPU, and "
                            "front-facing ConnectX/BlueField ports for the "
                            "scale-out network, plus a few E1.S NVMe drives for local "
                            "scratch. No power supplies and only small fans for the "
                            "parts without cold plates — "
                            "coolant and DC power arrive from the rack. A tray "
                            "pulls out for service on blind-mate liquid "
                            "quick-disconnects without draining the loop."
                        ),
                        novice=(
                            "Each tray is a complete computer cooled by liquid. It holds "
                            "two Grace processors (CPUs) and four Blackwell graphics "
                            "processors (GPUs), with two kinds of memory: LPDDR5X for the "
                            "CPUs and HBM3e for the GPUs. A fast link called NVLink-C2C "
                            "joins each CPU to its GPUs. On the front are network ports, on "
                            "parts called ConnectX and BlueField, that connect the tray to "
                            "other racks. There are also a few small solid-state drives "
                            "(E1.S NVMe) for temporary working files. The tray has no power "
                            "supplies. It has only small fans, for the parts that have no "
                            "cold plate, the metal block that liquid flows through to carry "
                            "heat away. Coolant and electrical power both come from the "
                            "rack. A tray can be pulled out for repair without emptying the "
                            "cooling pipes, because its liquid connectors seal themselves "
                            "when it is unplugged."
                        ),
                        expert=(
                            "A complete liquid-cooled node: two Grace CPUs, four Blackwell "
                            "GPUs, LPDDR5X and HBM3e, NVLink-C2C, front ConnectX/BlueField "
                            "ports and a few E1.S NVMe scratch drives. No PSUs, small fans "
                            "only for parts without cold plates; coolant and DC come from "
                            "the rack. Blind-mate quick-disconnects allow service without "
                            "draining the loop."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="gpu",
        name="GPUs",
        blurb=(
            "The reason the rack exists. All 72 GPUs are the same part, and "
            "after the NVLink fabric fuses they behave less like 72 cards "
            "than like one enormous accelerator."
        ),
        limits="72 GPUs per rack · ~1 kW each · liquid-cooled only",
        region_ids=_GPU_REGIONS,
        options=[
            CatalogOption(
                id="gpu-b200",
                name="NVIDIA Blackwell (GB200)",
                summary="The workhorse Blackwell GPU with HBM3e, two per superchip.",
                details=(
                    L(
                        standard=(
                            "Blackwell is NVIDIA's 2024-generation data-center GPU: "
                            "two reticle-limited dies joined into one chip, HBM3e "
                            "stacked memory, and a transformer engine that trains "
                            "and serves models in low-precision formats (FP8/FP4) "
                            "for speed. In this rack it never appears as a PCIe "
                            "card — it exists only soldered to a superchip under a "
                            "cold plate, drawing about a kilowatt."
                        ),
                        novice=(
                            "Blackwell is the graphics processor (GPU) NVIDIA introduced in "
                            "2024 for data centers. It is made of two pieces of silicon, "
                            "each as large as the manufacturing process allows, joined into "
                            "one chip. It has HBM3e, fast memory stacked in layers right "
                            "beside the processor. It also has what NVIDIA calls a "
                            "transformer engine, which trains and runs AI models using "
                            "compact number formats (FP8 and FP4) to go faster. In this "
                            "rack you never see it as a card that plugs into a slot. It "
                            "exists only soldered onto a superchip board, under a cold "
                            "plate that liquid flows through, and it draws about a kilowatt "
                            "of power."
                        ),
                        expert=(
                            "NVIDIA's 2024 data-center GPU: two reticle-limited dies in one "
                            "package, HBM3e, and a transformer engine for FP8/FP4. Here it "
                            "is never a PCIe card, only soldered to a superchip under a "
                            "cold plate, at about a kilowatt."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gpu-b300",
                name="NVIDIA Blackwell Ultra (GB300)",
                summary="The refresh: ~50% more HBM and more low-precision throughput.",
                details=(
                    L(
                        standard=(
                            "Blackwell Ultra raises HBM3e capacity per GPU (288 GB "
                            "class) and low-precision compute, targeted at "
                            "inference-heavy 'reasoning' workloads where a model "
                            "generates long chains of tokens per request. Choosing "
                            "it means choosing the GB300 NVL72 platform — GPU "
                            "generation and rack generation move together."
                        ),
                        novice=(
                            "Blackwell Ultra is the next version of the Blackwell GPU. Each "
                            "one has more HBM3e, the fast memory attached to the GPU, in "
                            "the 288 gigabyte class, and more computing power in the "
                            "compact number formats used to run AI models. It is aimed at "
                            "reasoning workloads, where most of the computing happens when "
                            "the model answers, because the model produces a long chain of "
                            "tokens (pieces of text) for each request. You cannot choose it "
                            "by itself. Choosing it means choosing the GB300 NVL72 version "
                            "of the rack, because the GPU generation and the rack "
                            "generation change together."
                        ),
                        expert=(
                            "More HBM3e per GPU (288 GB class) and more low-precision "
                            "compute, for inference-heavy reasoning workloads. It comes "
                            "only with the GB300 NVL72 platform; GPU and rack generation "
                            "move together."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cpu",
        name="CPUs",
        blurb=(
            "There is no Xeon or EPYC option here — the host processor is "
            "NVIDIA Grace, chosen because it couples to the GPUs over "
            "NVLink-C2C instead of PCIe."
        ),
        limits="36 Grace CPUs per rack · 72 Arm cores each",
        region_ids=_CPU_REGIONS,
        options=[
            CatalogOption(
                id="cpu-grace",
                name="NVIDIA Grace (72-core Arm)",
                summary="The feeder CPU: Arm cores + LPDDR5X the GPUs address directly.",
                details=(
                    L(
                        standard=(
                            "Grace is a 72-core Arm server CPU whose defining "
                            "feature is NVLink-C2C: a 900 GB/s chip-to-chip link to "
                            "its two Blackwell GPUs, several times faster than "
                            "PCIe. Its LPDDR5X memory extends the GPUs' reach — a "
                            "model or KV-cache can spill from HBM into CPU memory "
                            "without crossing a slow bus. The trays boot standard "
                            "Arm Linux, so the software stack is ordinary NVIDIA "
                            "CUDA on an unusual amount of hardware."
                        ),
                        novice=(
                            "Grace is NVIDIA's server processor (CPU). It has 72 cores and "
                            "uses the Arm design, the same family found in phones, not the "
                            "Intel or AMD design of most servers. What sets it apart is "
                            "NVLink-C2C, a direct chip-to-chip link to its two Blackwell "
                            "GPUs that carries 900 gigabytes per second. That is several "
                            "times faster than PCIe, the usual way a CPU talks to a GPU. "
                            "Grace's own memory, called LPDDR5X, acts as extra room for the "
                            "GPUs. An AI model, or the working notes it keeps while "
                            "answering (its KV-cache), can overflow from the GPU's memory "
                            "into the CPU's memory without having to cross a slow "
                            "connection. The trays start up with standard Linux for Arm. So "
                            "the software is the ordinary NVIDIA CUDA toolkit, running on "
                            "an unusual amount of hardware."
                        ),
                        expert=(
                            "A 72-core Arm CPU defined by NVLink-C2C: 900 GB/s to its two "
                            "Blackwell GPUs, several times PCIe. Its LPDDR5X lets a model "
                            "or KV-cache spill from HBM without crossing a slow bus. Trays "
                            "boot standard Arm Linux and run ordinary CUDA."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="nvlink",
        name="NVLink scale-up fabric",
        blurb=(
            "The fabric inside the rack — what fuses 72 GPUs into one "
            "domain. This is the component that separates rack-scale "
            "systems from a rack full of servers."
        ),
        limits="9 switch trays per rack · 1.8 TB/s per GPU · ~130 TB/s total",
        region_ids=["nvswitch-a", "nvswitch-b"],
        options=[
            CatalogOption(
                id="nvl-switchtray",
                name="NVLink switch tray (NVLink 5 Switch)",
                summary="NVSwitch ASICs cross-connecting every GPU to every other GPU.",
                details=(
                    L(
                        standard=(
                            "Each of the nine trays carries NVSwitch ASICs that "
                            "form an all-to-all crossbar: any GPU reaches any other "
                            "GPU's memory in one hop at NVLink generation-5 speed "
                            "(1.8 TB/s per GPU, both directions combined). The "
                            "trays sit at mid-rack so every copper run fits within "
                            "electrical reach — the fabric uses no optics at all "
                            "inside the rack."
                        ),
                        novice=(
                            "Each of the nine switch trays holds NVSwitch chips. Together "
                            "they connect every GPU to every other GPU, so any GPU can "
                            "reach the memory of any other in a single step. They do this "
                            "at the speed of the fifth generation of NVLink, which is 1.8 "
                            "terabytes per second for each GPU, counting both directions "
                            "together. The switch trays are placed in the middle of the "
                            "rack. That keeps every copper cable short enough for an "
                            "electrical signal to make the trip cleanly. As a result, the "
                            "connections inside the rack use no optical parts, such as "
                            "lasers and glass fibre, at all."
                        ),
                        expert=(
                            "Nine trays of NVSwitch ASICs form an all-to-all crossbar: any "
                            "GPU reaches any other's memory in one hop at NVLink 5 speed "
                            "(1.8 TB/s per GPU, bidirectional). Mid-rack placement keeps "
                            "every copper run within electrical reach, so there are no "
                            "optics in the rack."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="nvl-cartridge",
                name="NVLink cable cartridge",
                summary="The pre-built copper spine: 5,000+ cables, ~2 miles of wire (NVIDIA's figures).",
                details=(
                    L(
                        standard=(
                            "At the back of the rack, a factory-built cartridge of "
                            "more than five thousand copper cables — on the order "
                            "of two miles of conductor — connects every compute "
                            "tray to every switch tray. By NVIDIA's account, copper "
                            "instead of optics saves roughly 20 kW per rack in transceiver power and "
                            "removes thousands of failure-prone lasers; it is "
                            "possible only because the NVLink domain is kept inside "
                            "one physical rack. This cartridge is why the XE9712 "
                            "ships as an integrated rack rather than parts."
                        ),
                        novice=(
                            "At the back of the rack is a cartridge, built in the factory, "
                            "that holds more than five thousand copper cables. That is on "
                            "the order of two miles of wire. It connects every compute tray "
                            "to every switch tray. By NVIDIA's account, using copper and "
                            "not optical links saves roughly 20 kilowatts per rack, the "
                            "power that the optical transmitters would have used, and it "
                            "removes thousands of lasers, which are parts that tend to "
                            "fail. Copper only works over short distances, so this is "
                            "possible only because the whole group of linked GPUs is kept "
                            "inside one physical rack. This cartridge is the reason the "
                            "XE9712 is delivered as a finished rack and not as separate "
                            "parts."
                        ),
                        expert=(
                            "A factory-built rear cartridge of more than five thousand "
                            "copper cables, about two miles of conductor, joins every "
                            "compute tray to every switch tray. Per NVIDIA, copper saves "
                            "roughly 20 kW per rack in transceiver power and removes "
                            "thousands of lasers; it works only because the domain stays in "
                            "one rack. It is why the XE9712 ships integrated."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="scaleout",
        name="Scale-out networking",
        blurb=(
            "NVLink stops at the rack wall. These ports join racks into an "
            "AI factory — and carry every byte of training data and "
            "checkpoints in and out."
        ),
        limits="Per tray: 400–800 Gb/s class NICs/DPUs; fabric chosen per site",
        region_ids=_NIC_REGIONS,
        options=[
            CatalogOption(
                id="net-quantum",
                name="NVIDIA Quantum InfiniBand",
                summary="The classic HPC choice: lossless, in-network compute, lowest jitter.",
                details=(
                    L(
                        standard=(
                            "InfiniBand (Quantum-X switches with ConnectX adapters) "
                            "is the traditional fabric for large training clusters: "
                            "lossless delivery, remote direct memory access (RDMA), "
                            "and in-network reduction (SHARP) that sums gradients "
                            "inside the switches. Multi-rack training jobs "
                            "synchronize every step, so the slowest packet sets the "
                            "pace — which is why the scale-out fabric gets this "
                            "much engineering attention."
                        ),
                        novice=(
                            "InfiniBand is the network traditionally used to join large "
                            "training clusters. Here it is built from Quantum-X switches "
                            "and ConnectX network adapters. It has three properties that "
                            "matter. It does not lose data in transit. It supports remote "
                            "direct memory access, or RDMA, which lets one machine place "
                            "data straight into another's memory. And it has a feature "
                            "called SHARP that does some of the arithmetic inside the "
                            "switches themselves: it adds up the gradients, the correction "
                            "values the GPUs exchange while learning. A training job spread "
                            "over several racks brings all of them into step at the end of "
                            "every round. So the slowest piece of data sets the pace for "
                            "everyone. That is why so much engineering goes into the "
                            "network between racks."
                        ),
                        expert=(
                            "Quantum-X switches with ConnectX adapters: lossless delivery, "
                            "RDMA, and SHARP in-network reduction summing gradients in the "
                            "switches. Multi-rack training synchronizes every step, so the "
                            "slowest packet sets the pace."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-spectrumx",
                name="NVIDIA Spectrum-X Ethernet",
                summary="AI-tuned Ethernet: RoCE with congestion control built for training.",
                details=(
                    L(
                        standard=(
                            "Spectrum-X pairs Spectrum switches with BlueField "
                            "DPUs to make Ethernet behave for AI: RDMA over "
                            "Converged Ethernet (RoCE) with adaptive routing and "
                            "telemetry-driven congestion control. Sites choose it "
                            "to keep one network technology across the data center; "
                            "Dell pairs it with PowerSwitch SN-series hardware in "
                            "AI Factory designs."
                        ),
                        novice=(
                            "Spectrum-X is NVIDIA's way of making Ethernet, the everyday "
                            "data center network, suitable for AI. It combines Spectrum "
                            "switches with BlueField DPUs, which are network adapters with "
                            "their own processors. It uses RoCE, short for RDMA over "
                            "Converged Ethernet, which lets one machine place data straight "
                            "into another's memory across Ethernet. It also steers traffic "
                            "across different paths as conditions change, and it uses live "
                            "measurements from the network to slow senders down before "
                            "congestion builds. Sites choose it so that they have one kind "
                            "of network across the whole data center. In its AI Factory "
                            "designs, Dell pairs it with its PowerSwitch SN-series "
                            "switches."
                        ),
                        expert=(
                            "Spectrum switches plus BlueField DPUs: RoCE with adaptive "
                            "routing and telemetry-driven congestion control. Chosen to "
                            "keep one network technology across the data center; Dell pairs "
                            "it with PowerSwitch SN-series hardware."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="net-bluefield",
                name="NVIDIA BlueField-3 DPU",
                summary="A NIC with its own Arm cores: offloads storage, security, telemetry.",
                details=(
                    L(
                        standard=(
                            (
                                "The DPU (data processing unit) is "
                                + term("DPU", "a network adapter with its own Arm processors and accelerators")
                                + ". It terminates storage protocols (so GPUs stream training "
                                "data from PowerScale without host CPU work), enforces "
                                "isolation between tenants, and feeds telemetry to the "
                                "management plane. In multi-tenant AI clouds it is the trust "
                                "boundary."
                            )
                        ),
                        novice=(
                            "A DPU, or data processing unit, is a network adapter that "
                            "carries its own Arm processors and special-purpose chips. It "
                            "does three jobs here. It handles the storage protocols itself, "
                            "so the GPUs can pull training data from PowerScale storage "
                            "without the tray's main processor doing the work. It keeps "
                            "different customers (tenants) separated from one another. And "
                            "it sends measurements to the management system. In an AI cloud "
                            "shared by several customers, the DPU is the point where trust "
                            "is enforced."
                        ),
                        expert=(
                            "A NIC with its own Arm cores and accelerators. It terminates "
                            "storage protocols (PowerScale to GPU with no host CPU work), "
                            "enforces tenant isolation and feeds telemetry. In multi-tenant "
                            "AI clouds it is the trust boundary."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Liquid cooling",
        blurb=(
            "About ninety percent of ~120 kW leaves through water. The "
            "cooling loop is a first-class subsystem with its own power-on "
            "phase — liquid before silicon."
        ),
        limits="Sized for ~120 kW per rack; facility water required",
        region_ids=["cdu", "manifold"],
        options=[
            CatalogOption(
                id="cool-rcdu",
                name="Dell PowerCool in-rack CDU (RCDU)",
                summary="Rack-mounted pumps + heat exchanger; isolates rack loop from facility water.",
                details=(
                    L(
                        standard=(
                            "The coolant distribution unit circulates treated "
                            "coolant through the rack's manifolds and cold plates, "
                            "exchanging heat with the facility water loop through a "
                            "plate heat exchanger so the two liquids never mix. "
                            "Dell rates its PowerCool rack-mount CDU at up to "
                            "160 kW of cooling capacity. It leak-checks and primes "
                            "the loop before the management plane allows GPU "
                            "power-on, and modulates pump speed against cold-plate "
                            "temperatures at steady state."
                        ),
                        novice=(
                            "The coolant distribution unit, or CDU, pumps treated coolant "
                            "around the rack: through the manifolds, which are the pipes "
                            "running up the rack, and through the cold plates, the metal "
                            "blocks that sit on the hot chips. It passes the heat on to the "
                            "building's water system through a plate heat exchanger, a "
                            "stack of thin metal plates with one liquid on each side, so "
                            "the two liquids never mix. Dell rates its PowerCool rack-mount "
                            "CDU at up to 160 kilowatts of cooling. Before the management "
                            "system will let the GPUs power on, the CDU checks the pipes "
                            "for leaks and fills them. Once the rack is running, it speeds "
                            "the pumps up or slows them down according to the temperature "
                            "of the cold plates."
                        ),
                        expert=(
                            "Circulates treated coolant through manifolds and cold plates, "
                            "rejecting heat to facility water through a plate heat "
                            "exchanger. Dell rates the PowerCool rack-mount CDU at up to "
                            "160 kW. It leak-checks and primes before the management plane "
                            "permits GPU power-on, then modulates pump speed against "
                            "cold-plate temperature."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="cool-erdhx",
                name="PowerCool enclosed rear-door heat exchanger (eRDHx)",
                summary="Catches the air-cooled remainder so the row needs no extra room cooling.",
                details=(
                    L(
                        standard=(
                            "Not everything has a cold plate — DIMM-class parts, "
                            "NICs, and power shelves still shed some heat to air. "
                            "The enclosed rear-door heat exchanger captures that "
                            "remainder at the back of the rack and returns it to "
                            "the water loop, letting a dense AI row run in a room "
                            "with ordinary air handling. Dell claims it saves up to "
                            "60% of the energy required for cooling compared with "
                            "currently available solutions."
                        ),
                        novice=(
                            "Not every part has a cold plate, the liquid-cooled metal block "
                            "used on the hottest chips. Memory modules, network cards and "
                            "the power shelves still give off some heat into the air. The "
                            "enclosed rear-door heat exchanger is a door at the back of the "
                            "rack with water running through it. It catches that leftover "
                            "heat and puts it into the water system. That lets a row of "
                            "dense AI racks stand in a room with ordinary air conditioning. "
                            "Dell claims it saves up to 60% of the energy needed for "
                            "cooling, compared with the solutions currently available."
                        ),
                        expert=(
                            "DIMM-class parts, NICs and power shelves still reject heat to "
                            "air. The enclosed rear-door heat exchanger returns that "
                            "remainder to the water loop, so a dense row runs with ordinary "
                            "room air handling. Dell claims up to 60% cooling-energy "
                            "savings versus currently available solutions."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="power",
        name="Power",
        blurb=(
            "Rack power is centralized: shelves rectify facility AC to DC "
            "once, and a busbar distributes it to every tray. At 120 kW, "
            "power engineering is product engineering."
        ),
        limits="~120 kW per rack; redundant facility feeds recommended",
        region_ids=["power-shelf-a", "power-shelf-b"],
        options=[
            CatalogOption(
                id="pow-shelf",
                name="Power shelves + DC busbar",
                summary="Hot-swap rectifier banks feeding a copper spine every tray clips onto.",
                details=(
                    L(
                        standard=(
                            "Power shelves (33 kW each, six 5,500 W supplies, per "
                            "Dell's spec sheet) hold banks of hot-swappable rectifiers "
                            "(redundant across separate facility feeds) that "
                            "convert AC to direct current and energize the busbar "
                            "running the height of the rack. Trays have no power "
                            "supplies of their own — they blind-mate onto the "
                            "busbar. Centralizing conversion cuts losses. What a "
                            "failure costs follows from the shelf count: eight "
                            "split four and four between two feeds (NVIDIA's "
                            "count; Dell's was not found) still have "
                            f"{_EIGHT_KW} kW after a lost feed, for about "
                            f"{_LOAD_KW} kW of load, while six split three and "
                            f"three have {_SIX_KW} kW, {_SIX_PCT} percent of it. "
                            "Dell lists the XE9712's rack as the "
                            "IR9048, a 19-inch, 48U rack with an Open Rack v3 busbar; "
                            "the same busbar idea appears in the 21-inch IR7000 family."
                        ),
                        novice=(
                            "A power shelf is a drawer of power converters. By Dell's spec "
                            "sheet each shelf is rated at 33 kilowatts and holds six "
                            "supplies of 5,500 watts. The converters are called rectifiers. "
                            "They turn the building's alternating current (AC) into direct "
                            "current (DC), and they can be swapped while the rack is "
                            "running. They are fed from separate building power lines so "
                            "that one can cover for another. Their output goes onto the "
                            "busbar, a thick copper bar that runs the height of the rack. "
                            "The trays have no power supplies of their own. They simply "
                            "plug onto the busbar when pushed in. Converting the power in "
                            "one place wastes less of it. How much a lost incoming power "
                            "line costs depends on how many shelves there are. With eight, "
                            "four on each line (the number NVIDIA uses; we did not find "
                            f"Dell's), losing a line still leaves {_EIGHT_KW} kilowatts, more "
                            f"than the rack's roughly {_LOAD_KW}. With six, three on each, it "
                            f"leaves {_SIX_KW} kilowatts, {_SIX_PCT} percent of what the rack "
                            "needs. Dell lists the rack for the "
                            "XE9712 as the IR9048, a 19-inch-wide rack 48 units tall with a "
                            "busbar of the Open Rack v3 design. The same busbar idea "
                            "appears in Dell's 21-inch IR7000 racks."
                        ),
                        expert=(
                            "33 kW shelves of six 5,500 W hot-swap rectifiers (Dell's spec "
                            "sheet), redundant across facility feeds, energize the "
                            "full-height busbar; trays blind-mate onto it. Feed loss: eight "
                            f"shelves 4+4 (NVIDIA's count; Dell's not found) keep {_EIGHT_KW} "
                            f"kW against ~{_LOAD_KW}; six 3+3 keep {_SIX_KW} kW ({_SIX_PCT}%). "
                            "The rack is "
                            "the IR9048: 19-inch, 48U, Open Rack v3 busbar, the same idea "
                            "as the 21-inch IR7000 family."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb=(
            "One rack behaves like one system, so management spans levels: "
            "per-tray BMCs, whole-rack sequencing and interlocks, and "
            "cluster-level job health."
        ),
        limits="Rack management switch standard; cluster tools per site",
        region_ids=["mgmt"],
        options=[
            CatalogOption(
                id="mgmt-idrac",
                name="BMC path + Dell OpenManage",
                summary="Every tray's BMC reports to the rack switch; OME sees the fleet.",
                details=(
                    L(
                        standard=(
                            "Each tray carries a baseboard management controller "
                            "(OpenBMC on the base sled, with an iDRAC 10 variant) — "
                            "the same always-on service-processor role the iDRAC "
                            "twin explores — reachable through the rack management "
                            "switch even when trays are off. Dell OpenManage "
                            "Enterprise (OME) aggregates inventory, firmware, "
                            "telemetry, and the power/coolant interlocks across "
                            "racks, the way it does for ordinary PowerEdge fleets."
                        ),
                        novice=(
                            "Each tray has a baseboard management controller, or BMC. It is "
                            "a small computer that is always on and looks after the tray. "
                            "Here it runs OpenBMC software on the basic version of the "
                            "tray, and there is a version with Dell's iDRAC 10. It plays "
                            "the same role that the iDRAC twin in this collection explores. "
                            "It can be reached through the rack's management switch even "
                            "when the trays are switched off. Above it sits Dell OpenManage "
                            "Enterprise, or OME. It gathers the list of parts, the "
                            "versions of built-in software, the measurements, and the "
                            "safety locks on power and coolant from every rack, the same "
                            "way it does for ordinary PowerEdge servers."
                        ),
                        expert=(
                            "Per-tray BMC (OpenBMC on the base sled, with an iDRAC 10 "
                            "variant), reachable through the rack management switch with "
                            "trays off. OME aggregates inventory, firmware, telemetry and "
                            "the power/coolant interlocks across racks."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="mgmt-mission",
                name="NVIDIA Mission Control",
                summary="Cluster-level brain: job orchestration, fabric health, power steering.",
                details=(
                    L(
                        standard=(
                            "Mission Control operates the NVL72 fleet as an AI "
                            "factory: it validates the NVLink fabric, watches "
                            "per-GPU health, reroutes around failures, coordinates "
                            "checkpoint/restart for long training runs, and steers "
                            "power and cooling against the schedule. It is the "
                            "layer at which 'eight racks' starts to behave like "
                            "'one training computer'."
                        ),
                        novice=(
                            "Mission Control is NVIDIA's software for running a group of "
                            "these racks as one AI factory. It checks that the NVLink "
                            "connections between GPUs are sound. It watches the health of "
                            "every GPU and steers work around failures. For long training "
                            "runs it coordinates the saving of progress (checkpoints) and "
                            "restarting from them. It also adjusts power and cooling to "
                            "match what is scheduled to run. This is the layer where eight "
                            "racks start to behave like one computer for training."
                        ),
                        expert=(
                            "Operates the NVL72 fleet: validates the NVLink fabric, watches "
                            "per-GPU health, reroutes around failures, coordinates "
                            "checkpoint/restart and steers power and cooling against the "
                            "schedule. The layer where eight racks become one training "
                            "computer."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="storage",
        name="External storage",
        blurb=(
            "The trays carry only a few NVMe drives for local scratch — training data, "
            "checkpoints, and models live on external storage reached over "
            "the scale-out fabric."
        ),
        limits="Bulk storage is not in this rack — attaches over InfiniBand/Ethernet",
        region_ids=[],
        options=[
            CatalogOption(
                id="stor-powerscale",
                name="Dell PowerScale (F710/F910)",
                summary="Scale-out all-flash NAS feeding GPUs over RDMA.",
                details=(
                    L(
                        standard=(
                            "PowerScale is Dell's scale-out file system: all-flash "
                            "nodes that pool into one namespace and stream training "
                            "data to thousands of GPUs, with GPUDirect and "
                            "S3-over-RDMA paths that bypass host CPUs. "
                            "Checkpointing a trillion-parameter model writes "
                            "terabytes at once, so storage bandwidth directly sets "
                            "how often you can afford to checkpoint."
                        ),
                        novice=(
                            "PowerScale is Dell's file storage that grows by adding "
                            "machines. Its machines, called nodes, are built entirely on "
                            "flash. They join into one shared set of folders and send "
                            "training data to thousands of GPUs. It supports GPUDirect and "
                            "S3 over RDMA, two ways of delivering data that do not make the "
                            "servers' main processors do the work. When a job training a "
                            "trillion-parameter model saves its progress, called a "
                            "checkpoint, it writes terabytes at once. So the speed of the "
                            "storage directly decides how often you can afford to save."
                        ),
                        expert=(
                            "Dell's scale-out file system: all-flash nodes in one namespace "
                            "streaming to thousands of GPUs, with GPUDirect and "
                            "S3-over-RDMA paths bypassing host CPUs. Checkpoints are "
                            "terabytes at once, so storage bandwidth sets checkpoint "
                            "cadence."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="stor-objectscale",
                name="Dell ObjectScale",
                summary="Software-defined S3 object storage for multi-petabyte data lakes.",
                details=(
                    "ObjectScale serves the S3 object protocol on dense "
                    "PowerEdge nodes, scaling to multi-petabyte data lakes "
                    "— the raw-corpus tier behind the hot PowerScale tier. "
                    "With S3 over RDMA it feeds preprocessing and training "
                    "jobs directly, so the same lake that archives the "
                    "corpus can serve it."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="software",
        name="AI software stack",
        blurb=(
            "The rack ships into a validated stack: NVIDIA's AI platform on "
            "top, Dell's AI Factory designs around it, so the first "
            "training job is a configuration exercise, not an integration "
            "project."
        ),
        limits="Licensed per GPU or per node; versions move with the platform",
        region_ids=[],
        options=[
            CatalogOption(
                id="sw-nvai",
                name="NVIDIA AI Enterprise + NIM",
                summary="The supported CUDA platform plus packaged inference microservices.",
                details=(
                    L(
                        standard=(
                            "NVIDIA AI Enterprise is the supported distribution of "
                            "the CUDA stack — frameworks, drivers, and NIM (NVIDIA "
                            "Inference Microservices): pre-optimized, containerized "
                            "model servers that make a fused NVL72 domain "
                            "consumable by an application team as an API endpoint "
                            "rather than 72 GPUs to program."
                        ),
                        novice=(
                            "NVIDIA AI Enterprise is the version of NVIDIA's software that "
                            "comes with support. It includes CUDA, the toolkit programs use "
                            "to run on NVIDIA GPUs, along with the AI frameworks and the "
                            "drivers. It also includes NIM, short for NVIDIA Inference "
                            "Microservices. These are ready-made, already tuned packages "
                            "that each serve an AI model. With them, an application team "
                            "sees the rack's 72 linked GPUs as a single web address to send "
                            "requests to. They do not have to write programs for 72 GPUs."
                        ),
                        expert=(
                            "The supported CUDA distribution: frameworks, drivers and NIM, "
                            "containerized model servers that expose a fused NVL72 domain "
                            "to application teams as an API endpoint."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="sw-aifactory",
                name="Dell AI Factory validated designs",
                summary="Dell's tested blueprints joining racks, network, storage, and software.",
                details=(
                    L(
                        standard=(
                            "The Dell AI Factory with NVIDIA is a set of validated, "
                            "sized designs — compute racks, Spectrum-X or "
                            "InfiniBand fabric, PowerScale storage, and the "
                            "software stack — with the integration tested before "
                            "anything ships. The point is that an enterprise "
                            "buys an outcome (tokens per second, time to train) "
                            "rather than a parts list."
                        ),
                        novice=(
                            "The Dell AI Factory with NVIDIA is a set of complete designs "
                            "that Dell has tested and sized in advance. Each one covers the "
                            "compute racks, the network between them (Spectrum-X Ethernet "
                            "or InfiniBand), PowerScale storage and the software. The "
                            "pieces are tested together before anything is shipped. The "
                            "idea is that a company buys a result, such as a number of "
                            "tokens (pieces of text) produced per second or a time to train "
                            "a model. It does not buy a list of parts to assemble."
                        ),
                        expert=(
                            "Validated, sized designs: compute racks, Spectrum-X or "
                            "InfiniBand, PowerScale and the software stack, "
                            "integration-tested before shipping. The buyer purchases an "
                            "outcome, not a parts list."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="deployment",
        name="Delivery & integration",
        blurb=(
            "A 120 kW liquid-cooled rack is not slid into place by the IT "
            "team. Dell builds and tests the rack in the factory and lands "
            "it as a unit."
        ),
        limits="Ships as an integrated rack; site needs power + water ready",
        region_ids=[],
        options=[
            CatalogOption(
                id="dep-irss",
                name="Integrated Rack Scalable Systems (IRSS)",
                summary="Factory-integrated, cabled, burn-tested racks delivered plug-in ready.",
                details=(
                    L(
                        standard=(
                            "Under IRSS, Dell assembles the full rack — trays, "
                            "switch trays, cable cartridge, shelves, CDU — then "
                            "burn-tests it as a system before shipping, with "
                            "one-call support for everything inside the rack "
                            "afterward. On site it rolls into position and connects "
                            "to power, water, and network; the days of on-site "
                            "cabling that a 5,000-cable fabric would otherwise "
                            "demand simply never happen."
                        ),
                        novice=(
                            "IRSS is Dell's service for building the rack in the factory. "
                            "Dell puts the whole rack together: the compute trays, the "
                            "switch trays, the cable cartridge, the power shelves and the "
                            "cooling unit. It then tests it under load as one system before "
                            "shipping, and afterwards a single support call covers "
                            "everything inside the rack. At the customer's site the rack is "
                            "rolled into place and connected to power, water and the "
                            "network. A set of 5,000 cables would otherwise take days to "
                            "connect on site. That work simply never happens."
                        ),
                        expert=(
                            "Dell assembles the full rack (trays, switch trays, cartridge, "
                            "shelves, CDU), burn-tests it as a system and supports it with "
                            "one call. On site it connects to power, water and network; the "
                            "on-site cabling a 5,000-cable fabric would need never "
                            "happens."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dep-services",
                name="Dell AI Factory services",
                summary="Sizing, data-center readiness, and residency services around the rack.",
                details=(
                    "Services cover what surrounds the rack: facility "
                    "assessments for power and liquid readiness, cluster "
                    "design and bring-up, model-platform residencies. For "
                    "most enterprises the scarce resource is not budget but "
                    "people who have stood up an AI factory before — this "
                    "is how that experience is rented."
                ),
            ),
        ],
    ),
]
