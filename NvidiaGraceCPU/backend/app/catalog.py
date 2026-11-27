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

from .models import CatalogCategory, CatalogOption

_FANS = [f"fan-{i}" for i in range(1, 7)]
_MEMS = ["mem-a-1", "mem-a-2", "mem-b-1", "mem-b-2"]
_CPUS = ["cpu-a", "cpu-b"]

CATALOG: list[CatalogCategory] = [
    CatalogCategory(
        id="memory-placement",
        name="Memory placement: on the module or in slots",
        blurb=(
            "The decision this twin is about: whether memory is part of "
            "the processor module or plugs into slots beside it."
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
            ),
            CatalogOption(
                id="dimms-in-slots",
                name="DDR5 DIMMs in slots (the counterfactual)",
                summary=(
                    "The conventional arrangement: memory modules a "
                    "technician can add, remove and replace."
                ),
                details=(
                    "A DIMM (dual in-line memory module) is a small "
                    "board of memory chips that plugs into a slot on the "
                    "motherboard. The trace's counterfactual is the same "
                    "node with its memory moved to DDR5 DIMMs. One "
                    "DDR5-6400 channel carries 51.2 GB/s (6,400 million "
                    "transfers a second of 8 bytes), so matching 1,000 "
                    "GB/s takes 20 channels, one DIMM each. Charged at "
                    "the fivefold power NVIDIA claims, they draw 160 W "
                    "where the LPDDR5X draws 32 W. In return the slots "
                    "could take 4,640 GB more on illustrative module "
                    "sizes, and a failed DIMM is replaced alone. This is "
                    "a yardstick built from the same model, not a "
                    "product: no Grace server has DIMM slots."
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
            "Chosen when the module is ordered, and fixed from then on."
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
                    "NVIDIA lists up to 1,024 GB/s at 480 GB as at 240 "
                    "GB. That is 3.3 GB per core. The trace fits this "
                    "option, and its counterfactual fits the same 480 GB "
                    "as twenty 24 GB DIMMs so that only the placement "
                    "differs."
                ),
            ),
            CatalogOption(
                id="gb-960",
                name="960 GB",
                summary="The largest option, at lower listed bandwidth.",
                details=(
                    "NVIDIA lists the 960 GB Superchip at up to 768 GB/s "
                    "against 1,024 GB/s for the smaller sizes, so the "
                    "last doubling of capacity gives back a quarter of "
                    "the bandwidth. With no slots this is also the "
                    "ceiling: a workload that needs more memory per node "
                    "than 960 GB needs a different processor."
                ),
            ),
        ],
    ),
    CatalogCategory(
        id="processor-link",
        name="Link between the processors",
        blurb="What makes two processors on one module behave as one machine.",
        limits="NVLink-C2C, 900 GB/s (NVIDIA)",
        region_ids=["c2c"],
        options=[
            CatalogOption(
                id="nvlink-c2c",
                name="NVLink-C2C",
                summary="NVIDIA's coherent chip-to-chip link, here between two CPUs.",
                details=(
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
            "The fixed quantity the trace divides: how much the rack may draw."
        ),
        limits="20,000 W in the trace (illustrative): 33 Grace nodes, or 27 with DIMMs",
        region_ids=["rack-feed", "rack-nodes"],
        options=[
            CatalogOption(
                id="budget-20kw",
                name="A 20 kW air-cooled rack (the trace)",
                summary="Power-limited: the feed runs out before the mounting positions do.",
                details=(
                    "An illustrative budget. At 600 W per node under "
                    "full load the rack holds 33 nodes and 4,752 cores "
                    "in 19,800 W; a 34th would need 20,400 W. The DIMM "
                    "counterfactual at 728 W holds 27 nodes and 3,888 "
                    "cores. The difference is the memory column of the "
                    "ledger: 1,056 W rack-wide against 4,320 W. Change "
                    "the budget or the rest-of-node watts and the counts "
                    "change; the direction does not."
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
        blurb="One 500 W module concentrates processor and memory heat in one place.",
        limits="Server maker's choice; six fans drawn (assumption)",
        region_ids=_FANS,
        options=[
            CatalogOption(
                id="air-cooled",
                name="Air-cooled node",
                summary="A fan wall and one heatsink over the module.",
                details=(
                    "What the drawing shows. Because the memory is on "
                    "the module, the cooler that covers the processors "
                    "covers the memory too, and there are no rows of "
                    "DIMMs downstream needing their own airflow. The "
                    "other side of that convenience appears in the "
                    "trace's repair: reaching the memory means removing "
                    "the processors' cooling. Fan watts are part of the "
                    "illustrative 100 W for the rest of the node."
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
            "What has to be kept on the shelf, and what leaves the node "
            "when memory fails."
        ),
        limits="Replaceable unit for a memory fault: the module (the twin's reading; NVIDIA's datasheet says failed memory needs no field service)",
        region_ids=[*_CPUS, "c2c", *_MEMS],
        options=[
            CatalogOption(
                id="module-spare",
                name="Spare modules, not spare DIMMs",
                summary="A memory fault is cured by exchanging the whole module.",
                details=(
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
            ),
            CatalogOption(
                id="buy-capacity-up-front",
                name="Buy the memory you will need on day one",
                summary="There is no later: capacity is part of the order.",
                details=(
                    "A DIMM server can be bought with half its slots "
                    "empty and filled when the workload grows. A Grace "
                    "node cannot. The memory a node will need over its "
                    "whole service life has to be estimated at purchase, "
                    "and the cautious answer is to order the larger "
                    "option, which spends money early and, at 960 GB, "
                    "gives up bandwidth."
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
        blurb="NVIDIA's next server CPU, and what it does with the memory.",
        limits="Announced in full production March 16, 2026; partner systems in the second half of 2026 (NVIDIA)",
        region_ids=[],
        options=[
            CatalogOption(
                id="vera-cpu",
                name="NVIDIA Vera CPU",
                summary="88 NVIDIA-designed cores, LPDDR5X at up to 1.2 TB/s.",
                details=(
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
            ),
        ],
    ),
]
