"""Component catalog for the Grace CPU Superchip twin: backend data, not
frontend code, exactly like the chassis twins. Categories map onto the
anatomy's regions via ``region_ids`` so the UI can light up where an option
physically lives. Copy is written for a technically skilled reader new to the
product: vocabulary (LPDDR5X, ECC, DIMM, NVLink-C2C, BMC, SOCAMM) is spelled
out on first use.

The Superchip is a processor module, not a server, so this is not an
orderable configuration: each entry says what NVIDIA states about the module
and what is left to the server maker or is this twin's illustration."""

from __future__ import annotations

from twinkit.glossary import term

from .leveling import L
from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_MEMS = ["mem-a-1", "mem-a-2", "mem-b-1", "mem-b-2"]
_CPUS = ["cpu-a", "cpu-b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory-placement",
        name="Memory placement: on the module or in slots",
        blurb=(
            L(
                standard=(
                    "The decision this twin is about: whether memory is part of "
                    "the processor module or plugs into slots beside it."
                ),
                novice=(
                    "This is the decision the twin is about. Memory can be built "
                    "into the processor module for good. Or it can be separate "
                    "sticks that plug into slots beside the processor."
                ),
                expert=(
                    "The twin's subject: memory on the module or in slots."
                ),
            )
        ),
        limits="Grace: on the module, 0 DIMM slots, 0 GB upgradable in the field",
        region_ids=_MEMS,
        options=[
            CatalogOption(
                id="lpddr5x-on-module",
                name="LPDDR5X on the module (Grace)",
                summary=(
                    "Low-power memory with error correction, co-packaged "
                    "beside each processor; no slots."
                ),
                details=(
                    L(
                        standard=(
                            "LPDDR5X (low-power double data rate 5X) is the DRAM "
                            "standard of phones and thin laptops. NVIDIA fits it "
                            "to the Grace module with ECC (error-correcting code) "
                            "and states up to 500 GB/s per processor in about 16 "
                            "W, which it puts at one-fifth the power of "
                            "conventional DDR5. Its 2023 architecture post gives "
                            "a different comparison, one-eighth the power per "
                            "GB/s against eight-channel DDR5; the twin uses the "
                            "smaller advantage. Being on the module, the memory "
                            "has short connections and needs no slot. It also "
                            "cannot be added to or exchanged separately. The "
                            "trace computes both consequences."
                        ),
                        novice=(
                            "LPDDR5X stands for low-power double data rate 5X. It is the "
                            "kind of memory used in phones and thin laptops. NVIDIA fits it "
                            "to the Grace module with error correction (ECC), which catches "
                            "and fixes small mistakes in stored data. NVIDIA states up to "
                            "500 gigabytes per second for each processor using about 16 "
                            "watts, and says that is one-fifth of the power of the usual "
                            "server memory, DDR5. NVIDIA's architecture post of 2023 makes "
                            "a different comparison: one-eighth of the power for the same "
                            "speed, set against DDR5 on eight channels. The twin uses the "
                            "smaller of the two advantages. Because the memory is on the "
                            "module, its connections are short and it needs no slot. For "
                            "the same reason it cannot be added to, and it cannot be "
                            "swapped by itself. The playback works out what both of those "
                            "cost."
                        ),
                        expert=(
                            "LPDDR5X with ECC on the Grace module. NVIDIA: up to 500 GB/s "
                            "per processor in about 16 W, one-fifth the power of "
                            "conventional DDR5; its 2023 architecture post says one-eighth "
                            "the power per GB/s against eight-channel DDR5. The twin uses "
                            "the smaller advantage. Short connections, no slot; no upgrade, "
                            "no separate replacement. The trace computes both."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="dimms-in-slots",
                name="DDR5 DIMMs in slots (the counterfactual)",
                summary=(
                    "The conventional arrangement: memory modules a "
                    "technician can add, remove and replace."
                ),
                details=(
                    L(
                        standard=(
                            (
                                "A DIMM (dual in-line memory module) is "
                                + term("DIMM", "a small board of memory chips that plugs into a slot on the motherboard")
                                + ". The trace's counterfactual is the same node with its memory "
                                "moved to DDR5 DIMMs. One DDR5-6400 channel carries 51.2 GB/s "
                                "(6,400 million transfers a second of 8 bytes), so matching "
                                "1,000 GB/s takes 20 channels, one DIMM each. Charged at the "
                                "fivefold power NVIDIA claims, they draw 160 W where the "
                                "LPDDR5X draws 32 W. In return the slots could take 4,640 GB "
                                "more on illustrative module sizes, and a failed DIMM is "
                                "replaced alone. This is a yardstick built from the same model, "
                                "not a product: no Grace server has DIMM slots."
                            )
                        ),
                        novice=(
                            "A DIMM, short for dual in-line memory module, is a small board "
                            "of memory chips that plugs into a slot on the main board. The "
                            "comparison in the playback is the same server with its memory "
                            "moved onto DIMMs of the DDR5 type. One memory connection of "
                            "that type, called a channel, carries 51.2 gigabytes per "
                            "second. It makes 6,400 million transfers a second, of 8 bytes "
                            "each. So matching 1,000 gigabytes per second takes 20 "
                            "channels, with one DIMM on each. Counted at the fivefold power "
                            "NVIDIA claims, those DIMMs use 160 watts where the LPDDR5X "
                            "uses 32. In return, the slots could take 4,640 GB more memory, "
                            "going by illustrative sizes of stick, and a DIMM that fails is "
                            "replaced by itself. This comparison is a measuring stick built "
                            "from the same model. It is not a product. No Grace server has "
                            "DIMM slots."
                        ),
                        expert=(
                            "The counterfactual: the same node on DDR5 DIMMs. A DDR5-6400 "
                            "channel carries 51.2 GB/s, so 1,000 GB/s takes 20 channels, "
                            "one DIMM each: 160 W at NVIDIA's claimed fivefold power "
                            "against 32 W. In return 4,640 GB of headroom on illustrative "
                            "module sizes, and per-DIMM replacement. A yardstick, not a "
                            "product; no Grace server has DIMM slots."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="module",
        name="Processor module",
        blurb="How many Grace processors are on the module.",
        limits="Superchip: 2 x 72 cores, 500 W with memory (NVIDIA)",
        region_ids=[*_CPUS, "c2c"],
        options=[
            CatalogOption(
                id="grace-cpu-superchip",
                name="Grace CPU Superchip (two processors)",
                summary="144 Arm Neoverse V2 cores and up to 960 GB on one module.",
                details=(
                    L(
                        standard=(
                            "Two Grace processors of 72 Arm Neoverse V2 cores "
                            "each, joined by NVLink-C2C at 900 GB/s, with their "
                            "LPDDR5X on the same module. NVIDIA states 500 W for "
                            "the module including memory, from a 12 V supply, "
                            "and sizes the part against a two-socket x86 server. "
                            "NVIDIA's claims of twice the performance per watt "
                            "against such servers are NVIDIA's; the twin does "
                            "not model processor performance at all and holds "
                            "the cores equal in its comparison."
                        ),
                        novice=(
                            "This module has two Grace processors. Each has 72 cores of an "
                            "Arm design called Neoverse V2. The two are joined by a fast "
                            "link called NVLink-C2C at 900 gigabytes per second, and their "
                            "LPDDR5X memory is on the same module. NVIDIA states that the "
                            "module uses 500 watts including its memory, taken at 12 volts. "
                            "NVIDIA compares the part with a conventional server that has "
                            "two x86 processors. It claims twice the performance for each "
                            "watt against such servers. That claim is NVIDIA's. The twin "
                            "does not model how fast the processors are at all. Its "
                            "comparison keeps the cores the same on both sides."
                        ),
                        expert=(
                            "Two 72-core Neoverse V2 Grace processors joined by NVLink-C2C "
                            "at 900 GB/s, LPDDR5X on the module. NVIDIA: 500 W including "
                            "memory, 12 V, sized against two-socket x86. Its 2x "
                            "performance-per-watt claim is NVIDIA's; the twin models no "
                            "processor performance and holds cores equal."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="grace-cpu-c1",
                name="Grace CPU C1 (one processor)",
                summary="72 cores with 120, 240 or 480 GB on the module.",
                details=(
                    "The single-processor configuration. NVIDIA lists 72 "
                    "cores, LPDDR5X of 120, 240 or 480 GB on the module, "
                    "and a configurable 140 W to 250 W for processor and "
                    "memory together, for edge, telecom and storage "
                    "servers. The memory arrangement is the same as the "
                    "Superchip's, so the same trade applies; the trace "
                    "models the two-processor module only."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="memory-capacity",
        name="Memory capacity",
        blurb=(
            L(
                standard=(
                    "Chosen when the module is ordered, and fixed from then on."
                ),
                novice=(
                    "The amount of memory is chosen when the module is ordered. "
                    "After that it can never be changed."
                ),
                expert=(
                    "Set at order; fixed."
                ),
            )
        ),
        limits="240, 480 or 960 GB per Superchip (NVIDIA); none can be added later",
        region_ids=_MEMS,
        options=[
            CatalogOption(
                id="gb-240",
                name="240 GB",
                summary="The smallest Superchip option, at full bandwidth.",
                details=(
                    "NVIDIA lists up to 1,024 GB/s of memory bandwidth "
                    "at this size. It is 1.7 GB per core, which suits "
                    "compute-bound work and little else. A node ordered "
                    "at 240 GB stays at 240 GB."
                ),
            ),
            CatalogOption(
                id="gb-480",
                name="480 GB",
                summary="The size the trace uses: the largest listed at full bandwidth.",
                details=(
                    L(
                        standard=(
                            "NVIDIA lists up to 1,024 GB/s at 480 GB as at 240 "
                            "GB. That is 3.3 GB per core. The trace fits this "
                            "option, and its counterfactual fits the same 480 GB "
                            "as twenty 24 GB DIMMs so that only the placement "
                            "differs."
                        ),
                        novice=(
                            "NVIDIA lists the same memory speed at 480 GB as at 240 GB, up "
                            "to 1,024 gigabytes per second. Spread over the module's cores, "
                            "480 GB comes to 3.3 GB for each. The playback fits this "
                            "option. Its comparison server has the same 480 GB, made up of "
                            "twenty plug-in sticks of 24 GB each. That way the only thing "
                            "that differs between the two is where the memory sits."
                        ),
                        expert=(
                            "Up to 1,024 GB/s at 480 GB, as at 240 GB; 3.3 GB per core. The "
                            "trace's option; the counterfactual fits the same 480 GB as "
                            "twenty 24 GB DIMMs so only placement differs."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="gb-960",
                name="960 GB",
                summary="The largest option, at lower listed bandwidth.",
                details=(
                    L(
                        standard=(
                            "NVIDIA lists the 960 GB Superchip at up to 768 GB/s "
                            "against 1,024 GB/s for the smaller sizes, so the "
                            "last doubling of capacity gives back a quarter of "
                            "the bandwidth. With no slots this is also the "
                            "ceiling: a workload that needs more memory per node "
                            "than 960 GB needs a different processor."
                        ),
                        novice=(
                            "NVIDIA lists the module with 960 GB at a memory speed of up to "
                            "768 gigabytes per second. The smaller sizes are listed at "
                            "1,024. So going from 480 GB to 960 GB doubles the amount of "
                            "memory and gives up a quarter of the speed. Because there are "
                            "no slots, 960 GB is also the upper limit. Work that needs more "
                            "memory than that in each server needs a different processor."
                        ),
                        expert=(
                            "960 GB is listed at up to 768 GB/s against 1,024 GB/s: the "
                            "last doubling costs a quarter of the bandwidth. With no slots "
                            "it is the ceiling."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor-link",
        name="Link between the processors",
        blurb=L(
            standard=(
                "What makes two processors on one module behave as one machine."
            ),
            novice=(
                "The link that makes the two processors on one module work "
                "together as a single machine."
            ),
            expert=(
                "The CPU-to-CPU link on the module."
            ),
        ),
        limits="NVLink-C2C, 900 GB/s (NVIDIA)",
        region_ids=["c2c"],
        options=[
            CatalogOption(
                id="nvlink-c2c",
                name="NVLink-C2C",
                summary="NVIDIA's coherent chip-to-chip link, here between two CPUs.",
                details=(
                    L(
                        standard=(
                            "NVLink-C2C joins the module's two processors at 900 "
                            "GB/s. In NVIDIA's Grace Hopper and Grace Blackwell "
                            "parts the same link joins a Grace processor to a "
                            "GPU, which is the subject of DellProMaxGB300/ and "
                            "the trays of DellPowerEdgeXE9712/. On the CPU-only "
                            "Superchip both ends are processors, and each keeps "
                            "its own LPDDR5X, so the operating system sees two "
                            "memory nodes on one module (DellPowerEdgeR9810/ is "
                            "the twin about having only one)."
                        ),
                        novice=(
                            "NVLink-C2C joins the two processors on the module at 900 "
                            "gigabytes per second. In two other NVIDIA products, Grace "
                            "Hopper and Grace Blackwell, the same link joins a Grace "
                            "processor to a GPU. Those are the subject of the "
                            "DellProMaxGB300 twin and of the trays in the "
                            "DellPowerEdgeXE9712 twin. On this module, which has no GPU, "
                            "both ends of the link are processors. Each processor keeps its "
                            "own memory. So the operating system sees two separate regions "
                            "of memory on the one module. Another twin, DellPowerEdgeR9810, "
                            "is about a server that has only one."
                        ),
                        expert=(
                            "900 GB/s between the module's two processors. Joins Grace to a "
                            "GPU in Grace Hopper and Grace Blackwell (DellProMaxGB300/, "
                            "DellPowerEdgeXE9712/). Here both ends are CPUs, each with its "
                            "own LPDDR5X, so the OS sees two NUMA nodes on one module "
                            "(DellPowerEdgeR9810/ is the single-node case)."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="expansion",
        name="Expansion and networking",
        blurb="What the module offers the rest of the server.",
        limits="Up to 8 x PCIe Gen 5 x16, 128 lanes (NVIDIA); slots are the server maker's",
        region_ids=["riser-1", "riser-2", "nic", "drive-bay"],
        options=[
            CatalogOption(
                id="pcie-gen5",
                name="PCIe Gen 5 from the module",
                summary="Eight x16 interfaces that can be split into narrower links.",
                details=(
                    "NVIDIA states up to eight PCIe Gen 5 x16 interfaces "
                    "with bifurcation. Network cards, drives and any "
                    "accelerator attach here. How many lanes reach "
                    "slots, and which cards are offered, depends on the "
                    "server; the risers, network card and drive bay in "
                    "the drawing are illustrative, and their draw is "
                    "inside the 100 W the trace charges to the rest of "
                    "the node."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="rack-power",
        name="Rack power budget",
        blurb=(
            L(
                standard=(
                    "The fixed quantity the trace divides: how much the rack may draw."
                ),
                novice=(
                    "The one fixed amount that the playback divides up: how much "
                    "electricity the rack is allowed to draw."
                ),
                expert=(
                    "The fixed quantity: the rack's power limit."
                ),
            )
        ),
        limits="20,000 W in the trace (illustrative): 33 Grace nodes, or 27 with DIMMs",
        region_ids=["rack-feed", "rack-nodes"],
        options=[
            CatalogOption(
                id="budget-20kw",
                name="A 20 kW air-cooled rack (the trace)",
                summary="Power-limited: the feed runs out before the mounting positions do.",
                details=(
                    L(
                        standard=(
                            "An illustrative budget. At 600 W per node under "
                            "full load the rack holds 33 nodes and 4,752 cores "
                            "in 19,800 W; a 34th would need 20,400 W. The DIMM "
                            "counterfactual at 728 W holds 27 nodes and 3,888 "
                            "cores. The difference is the memory column of the "
                            "ledger: 1,056 W rack-wide against 4,320 W. Change "
                            "the budget or the rest-of-node watts and the counts "
                            "change; the direction does not."
                        ),
                        novice=(
                            "This limit is an illustrative figure. A server working flat "
                            "out uses 600 watts. At that rate the rack holds 33 servers, "
                            "with 4,752 cores, using 19,800 watts. A 34th server would need "
                            "20,400 watts, which is over the limit. The comparison server "
                            "with plug-in memory uses 728 watts, so that rack holds 27 "
                            "servers and 3,888 cores. The whole difference comes from the "
                            "memory. Across the rack, memory uses 1,056 watts in the first "
                            "case and 4,320 watts in the second. Change the limit, or the "
                            "watts allowed for the rest of each server, and the counts "
                            "change. Which design fits more servers does not change."
                        ),
                        expert=(
                            "Illustrative. At 600 W per node: 33 nodes, 4,752 cores, 19,800 "
                            "W; a 34th needs 20,400 W. DIMM counterfactual at 728 W: 27 "
                            "nodes, 3,888 cores. The difference is the memory column: 1,056 "
                            "W against 4,320 W rack-wide. Other inputs move the counts, not "
                            "the direction."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="denser-rack",
                name="A denser, liquid-cooled rack",
                summary="A larger budget, the same division.",
                details=(
                    "Higher-density racks raise the budget several "
                    "times over and usually move to liquid cooling. The "
                    "arithmetic is unchanged: nodes are the budget "
                    "divided by a node's watts. For the successor "
                    "generation NVIDIA describes a rack of 256 "
                    "liquid-cooled Vera CPUs, and DellPowerEdgeM9825/ "
                    "is the twin about a CPU-only liquid-cooled rack "
                    "whose cores must be paid for in both power and "
                    "coolant. This twin models only the 20 kW case."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="cooling",
        name="Cooling",
        blurb=L(
            standard=(
                "One 500 W module concentrates processor and memory heat in one place."
            ),
            novice=(
                "A single module that uses 500 watts puts the heat of the "
                "processors and of the memory together in one place."
            ),
            expert=(
                "CPU and memory heat in one 500 W spot."
            ),
        ),
        limits="Server maker's choice; six fans drawn (assumption)",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="air-cooled",
                name="Air-cooled node",
                summary="A fan wall and one heatsink over the module.",
                details=(
                    L(
                        standard=(
                            "What the drawing shows. Because the memory is on "
                            "the module, the cooler that covers the processors "
                            "covers the memory too, and there are no rows of "
                            "DIMMs downstream needing their own airflow. The "
                            "other side of that convenience appears in the "
                            "trace's repair: reaching the memory means removing "
                            "the processors' cooling. Fan watts are part of the "
                            "illustrative 100 W for the rest of the node."
                        ),
                        novice=(
                            "This is what the drawing shows. Because the memory is on the "
                            "module, the cooler that sits over the processors covers the "
                            "memory as well. There are no rows of memory sticks further "
                            "back that need a flow of air of their own. The repair in the "
                            "playback shows the other side of that convenience. To get at "
                            "the memory, someone has to take off the processors' cooling. "
                            "The electricity the fans use is counted inside the "
                            "illustrative 100 watts for the rest of the server."
                        ),
                        expert=(
                            "As drawn: one cooler covers processors and memory, with no "
                            "DIMM rows downstream. The cost shows in the repair: reaching "
                            "memory means removing the CPU cooling. Fan watts sit in the "
                            "illustrative 100 W."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="liquid-cooled",
                name="Liquid-cooled node",
                summary="A cold plate over the module in place of the heatsink.",
                details=(
                    "Grace servers are also built with direct liquid "
                    "cooling, where a cold plate takes the module's heat "
                    "to a coolant loop (see DellIR7000/ for the loop). "
                    "The twin does not model it. A cold plate would "
                    "lower the fan share of the node's watts, and it "
                    "makes a module swap a wetter job."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="service",
        name="Service and spares",
        blurb=(
            L(
                standard=(
                    "What has to be kept on the shelf, and what leaves the node "
                    "when memory fails."
                ),
                novice=(
                    "Two things are covered here: which spare parts have to be kept "
                    "on the shelf, and what has to come out of a server when its "
                    "memory fails."
                ),
                expert=(
                    "Spares held, and what leaves the node on a memory fault."
                ),
            )
        ),
        limits="Replaceable unit for a memory fault: the module (the twin's reading; NVIDIA's datasheet says failed memory needs no field service)",
        region_ids=[*_CPUS, "c2c", *_MEMS],
        options=[
            CatalogOption(
                id="module-spare",
                name="Spare modules, not spare DIMMs",
                summary="A memory fault is cured by exchanging the whole module.",
                details=(
                    L(
                        standard=(
                            "With the memory co-packaged, the smallest unit a "
                            "technician can exchange for a memory fault is the "
                            "Superchip, or in some servers the board it is fixed "
                            "to: 480 GB and 144 cores for one bad device, where "
                            "a DIMM server replaces one 24 GB module. The trace "
                            "allows 120 minutes against 20 (both illustrative). "
                            "NVIDIA publishes no field procedure in the sources "
                            "this twin read, so this is a reading of the "
                            "hardware, not documented practice. NVIDIA's "
                            "datasheet in fact says the opposite is intended: "
                            "the co-packaged memory uses a provisioning and "
                            "error-detection technique that, in NVIDIA's words, "
                            "eliminates the need to service or replace failed "
                            "memory in the field. The twin could not check that "
                            "claim. An operator who does not rely on it plans "
                            "by holding spare modules or spare nodes."
                        ),
                        novice=(
                            "Because the memory is built onto the module, the smallest part "
                            "a technician can swap to cure a memory fault is the whole "
                            "module. In some servers it is the whole board the module is "
                            "fixed to. That means replacing 480 GB of memory and 144 cores "
                            "because of one bad memory chip. In a server with plug-in "
                            "memory, the technician replaces one 24 GB stick. The playback "
                            "allows 120 minutes for the module and 20 for the stick, both "
                            "illustrative. The NVIDIA sources this twin read do not publish "
                            "a repair procedure. So this is a reading of the hardware and "
                            "not a description of how anyone is known to do it. NVIDIA's "
                            "datasheet in fact says that the opposite is intended. It says "
                            "the memory uses a technique of spare capacity and error "
                            "detection that, in NVIDIA's words, eliminates the need to "
                            "service or replace failed memory in the field. The twin could "
                            "not check that claim. A company that does not want to rely on "
                            "it plans by keeping spare modules or spare servers."
                        ),
                        expert=(
                            "With co-packaged memory the field-replaceable unit for a "
                            "memory fault is the Superchip, or the board it is fixed to: "
                            "480 GB and 144 cores for one bad device, against one 24 GB "
                            "DIMM. The trace allows 120 minutes against 20 (illustrative). "
                            "No field procedure is published in the sources read; this is a "
                            "reading of the hardware. NVIDIA's datasheet says provisioning "
                            "and error detection eliminate the need to service failed "
                            "memory in the field, which the twin could not check. "
                            "Otherwise, hold spare modules or nodes."
                        ),
                    )
                ),
            ),
            CatalogOption(
                id="buy-capacity-up-front",
                name="Buy the memory you will need on day one",
                summary="There is no later: capacity is part of the order.",
                details=(
                    L(
                        standard=(
                            "A DIMM server can be bought with half its slots "
                            "empty and filled when the workload grows. A Grace "
                            "node cannot. The memory a node will need over its "
                            "whole service life has to be estimated at purchase, "
                            "and the cautious answer is to order the larger "
                            "option, which spends money early and, at 960 GB, "
                            "gives up bandwidth."
                        ),
                        novice=(
                            "A server with plug-in memory can be bought with half its slots "
                            "empty and filled up when the work grows. A Grace server "
                            "cannot. The amount of memory a server will need over its whole "
                            "working life has to be estimated on the day it is bought. The "
                            "careful answer is to order the larger option. That spends "
                            "money early. At 960 GB it also gives up some memory speed."
                        ),
                        expert=(
                            "A DIMM server can be bought half-populated; a Grace node "
                            "cannot. Lifetime memory need is estimated at purchase, and the "
                            "cautious larger option spends early and, at 960 GB, gives up "
                            "bandwidth."
                        ),
                    )
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="management",
        name="Management",
        blurb="The controller that powers the node and records its faults.",
        limits="Belongs to the server maker's board, not the module",
        region_ids=["bmc", "psu-1", "psu-2"],
        options=[
            CatalogOption(
                id="bmc",
                name="Baseboard management controller",
                summary="A small independent computer on standby power.",
                details=(
                    "The BMC wakes when AC is applied, sequences the "
                    "node's power, and logs hardware events. In the "
                    "trace it is the only thing drawing power on "
                    "standby, 10 W (illustrative), and it is where the "
                    "uncorrectable memory errors are recorded that lead "
                    "to the node being drained. DellIDRAC/ is the twin "
                    "about such a controller in detail."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="successor",
        name="Successor: the Vera CPU",
        blurb=L(
            standard=(
                "NVIDIA's next server CPU, and what it does with the memory."
            ),
            novice=(
                "The server processor NVIDIA makes after Grace, and how it "
                "handles memory."
            ),
            expert=(
                "Grace's successor and its memory arrangement."
            ),
        ),
        limits="Announced in full production March 16, 2026; partner systems in the second half of 2026 (NVIDIA)",
        region_ids=[],
        options=[
            CatalogOption(
                id="vera-cpu",
                name="NVIDIA Vera CPU",
                summary="88 NVIDIA-designed cores, LPDDR5X at up to 1.2 TB/s.",
                details=(
                    L(
                        standard=(
                            "NVIDIA's March 16, 2026 release describes Vera as "
                            "88 custom Olympus cores, each running two threads, "
                            "with an LPDDR5X memory subsystem of up to 1.2 TB/s "
                            "that NVIDIA says gives twice the bandwidth at half "
                            "the power of general-purpose CPUs. NVIDIA said it "
                            "was in full production with partner systems in the "
                            "second half of 2026, sold both alone in one- and "
                            "two-socket servers and beside Rubin GPUs (see "
                            "DellPowerEdgeXE8812/). NVIDIA's Vera product page, "
                            "not that release, puts the memory on SOCAMM, which "
                            "it calls detachable, field-replaceable modules "
                            "with upgradable capacity, up to 1.5 TB per "
                            "processor. NVIDIA and Oracle announced general "
                            "availability on Oracle's cloud on October 27, "
                            "2026. Vera keeps Grace's low-power memory and "
                            "takes back the slot this twin shows Grace giving "
                            "up. ServeTheHome photographed the same modules "
                            "beside Grace processors on GB300 boards in March "
                            "2025, so the move began before Vera. "
                            "DellProPrecision5/ is the twin about the same "
                            "move in a laptop, where LPDDR5X sits on a "
                            "screwed-down LPCAMM2 module. The twin does not "
                            "model Vera."
                        ),
                        novice=(
                            "NVIDIA's announcement of March 16, 2026 describes Vera as "
                            "having 88 cores of NVIDIA's own design, called Olympus, each "
                            "able to run two streams of work at once. Its LPDDR5X memory "
                            "moves up to 1.2 terabytes per second. NVIDIA says that is "
                            "twice the speed at half the power of general-purpose "
                            "processors. NVIDIA said Vera was in full production, with "
                            "servers from its partners due in the second half of 2026. It "
                            "is sold in servers with one or two processors and no GPUs, and "
                            "also beside NVIDIA's Rubin GPUs, as in the DellPowerEdgeXE8812 "
                            "twin. A different NVIDIA page, the product page for Vera, says "
                            "where the memory goes. It is on modules called SOCAMM, which "
                            "NVIDIA calls detachable and replaceable in the field, with "
                            "capacity that can be upgraded, up to 1.5 TB for each "
                            "processor. NVIDIA and Oracle announced on October 27, 2026 "
                            "that Vera was generally available on Oracle's cloud. So Vera "
                            "keeps the low-power memory that Grace uses and takes back the "
                            "slot that this twin shows Grace giving up. The website "
                            "ServeTheHome photographed the same modules beside Grace "
                            "processors on GB300 boards in March 2025, so the change began "
                            "before Vera. The DellProPrecision5 twin is about the same "
                            "change in a laptop, where LPDDR5X sits on a screwed-down "
                            "module called LPCAMM2. The twin does not model Vera."
                        ),
                        expert=(
                            "Vera (NVIDIA, March 16, 2026): 88 custom Olympus cores, two "
                            "threads each, LPDDR5X at up to 1.2 TB/s, claimed twice the "
                            "bandwidth at half the power of general-purpose CPUs; full "
                            "production, partner systems in 2H 2026, standalone and beside "
                            "Rubin GPUs (DellPowerEdgeXE8812/). Its product page puts the "
                            "memory on SOCAMM: detachable, field-replaceable, upgradable, "
                            "up to 1.5 TB per processor. GA on Oracle's cloud October 27, "
                            "2026. Keeps the low-power memory, takes back the slot. SOCAMM "
                            "was photographed beside Grace on GB300 boards in March 2025 "
                            "(ServeTheHome). See DellProPrecision5/ for the laptop "
                            "analogue. Not modelled here."
                        ),
                    )
                ),
            ),
        ],
    ),
]
