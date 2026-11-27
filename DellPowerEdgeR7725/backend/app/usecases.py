"""Three workloads an R7725 with CXL memory is considered for, as data.

Each config line resolves against ``catalog.py`` (``tests/test_catalog.py``).
All three are representative scenarios, not Dell customer accounts, and
their figures are illustrative unless the anatomy sources say otherwise.
"""

from __future__ import annotations

from .models import Stat, UseCase, UseCaseItem

USE_CASES: list[UseCase] = [
    UseCase(
        id="in-memory-database",
        title="An in-memory database that outgrew 6 TB",
        summary=(
            "A database that must stay in memory has grown past what 24 "
            "DIMM slots hold, and the team does not want to split it "
            "across servers."
        ),
        narrative=[
            "The database is 7.2 TB resident and growing. The largest "
            "build the DIMM slots allow is 6 TB. The usual answers are to "
            "shard the data across two machines, which means changing the "
            "application, or to let part of it page to flash, which means "
            "accesses that take tens of microseconds.",
            "With four CXL cards the server has 8,192 GB. The database "
            "starts exactly as it did before. It fills the DIMMs, the last "
            "1.2 TB lands on the processor-less NUMA node, and nothing is "
            "swapped. This is the trace this twin plays.",
            "The first hour is slower than the rest. About a third of what "
            "spilled is hot data, and until the kernel has moved it back "
            "the mean access latency in the twin's model is about 133 ns "
            "rather than 105 ns. The team watches the kernel's promotion "
            "and demotion counters settle before taking measurements. "
            "They also check that the hot set fits in the DIMMs; if it did "
            "not, tiering could not hide the link.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="r7725", qty=1,
                        rationale="One server holds the whole dataset; no sharding."),
            UseCaseItem(category_id="dimms", option_id="rdimm-256", qty=24,
                        rationale="Every slot full: the fast tier at its maximum."),
            UseCaseItem(category_id="cxl", option_id="cxl-4x128", qty=4,
                        rationale="2,048 GB beyond the slots, for the cold two-thirds."),
            UseCaseItem(category_id="presentation", option_id="special-purpose", qty=1,
                        rationale="The OS must know which memory is slow in order to tier."),
            UseCaseItem(category_id="tiering", option_id="demote-promote", qty=1,
                        rationale="Brings the hot pages that spilled back to the DIMMs."),
        ],
        outcomes=[
            Stat(label="Resident dataset", value="7,200 GB on a 6 TB board (illustrative)"),
            Stat(label="Application changes", value="0"),
            Stat(label="Swapped to disk", value="0 GB"),
            Stat(label="Mean access after tiering", value="about 105 ns in the twin's model, against 100 ns"),
        ],
    ),
    UseCase(
        id="dense-virtualization",
        title="384 cores of virtual machines without stranding the cores",
        summary=(
            "A virtualization host with dense-core processors runs out of "
            "memory to sell long before it runs out of cores."
        ),
        narrative=[
            "Two 192-core processors give 384 cores. With 96 GB modules "
            "in all 24 slots the host has 2,304 GB, or 6 GB per core. The "
            "operator's virtual machines want 8 GB per core, so a quarter "
            "of the cores would sit unsold.",
            "Dell's smaller CXL build adds two cards of four 96 GB modules: "
            "768 GB, for 3,072 GB and 8 GB per core. The hypervisor sees a "
            "third NUMA node with no processors. Whether it can tier "
            "guest memory onto that node, and how well, depends on the "
            "hypervisor; this twin models Linux's mechanisms and makes no "
            "claim about others.",
            "The honest comparison is against 128 GB modules in every "
            "slot, which reaches the same 3,072 GB with no link in the "
            "way. The CXL build is worth it only if it costs less or if "
            "the modules are already owned. That is a pricing question, "
            "and Dell supports only the specific builds its guide lists.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="r7725", qty=1,
                        rationale="Two sockets, 24 slots."),
            UseCaseItem(category_id="processor", option_id="epyc-dense", qty=2,
                        rationale="Core count is what the operator sells."),
            UseCaseItem(category_id="dimms", option_id="rdimm-96", qty=24,
                        rationale="The base Dell requires for the smaller CXL build."),
            UseCaseItem(category_id="cxl", option_id="cxl-2x96", qty=2,
                        rationale="768 GB more, one card per processor."),
            UseCaseItem(category_id="networking", option_id="ocp-nic-3", qty=2,
                        rationale="Networking that does not use the riser slots the cards need."),
        ],
        outcomes=[
            Stat(label="Memory per core", value="6 GB with DIMMs alone, 8 GB with the cards (arithmetic)"),
            Stat(label="Riser slots used for memory", value="2 of 8"),
            Stat(label="Alternative without CXL", value="24 x 128 GB reaches the same total"),
        ],
    ),
    UseCase(
        id="analytics-with-a-cold-tail",
        title="Analytics with a small hot set and a long cold tail",
        summary=(
            "A query engine keeps years of data in memory, but most "
            "queries touch the last few weeks."
        ),
        narrative=[
            "This is the workload tiering suits best. The recent data is a "
            "small fraction of the bytes and almost all of the accesses. "
            "The old data has to be in memory so that the occasional long "
            "query does not wait on storage, but it is rarely read.",
            "After the kernel has sorted the pages, the cold tail sits in "
            "CXL memory and the hot set in the DIMMs. In the twin's model "
            "a workload with nine accesses in ten going to a third of the "
            "data sends 2.5% of accesses across the link. A more skewed "
            "workload sends fewer.",
            "A long scan over the cold tail is where the cost returns. It "
            "reads CXL memory at the link's bandwidth, and four eight-lane "
            "links carry roughly a tenth of what 24 DDR5 channels can "
            "(link arithmetic, assuming PCIe Gen5; Dell does not publish "
            "the card's link speed). The scan finishes without touching a "
            "drive. It does not finish at DIMM speed.",
        ],
        config=[
            UseCaseItem(category_id="platform", option_id="r7725", qty=1,
                        rationale="One node keeps the whole history in memory."),
            UseCaseItem(category_id="dimms", option_id="rdimm-256", qty=24,
                        rationale="The hot set must fit here for tiering to pay off."),
            UseCaseItem(category_id="cxl", option_id="cxl-4x128", qty=4,
                        rationale="Holds the cold tail."),
            UseCaseItem(category_id="tiering", option_id="demote-promote", qty=1,
                        rationale="Follows the hot set as it moves forward in time."),
            UseCaseItem(category_id="storage", option_id="e3s-40", qty=1,
                        rationale="Source data and checkpoints; not used as swap."),
            UseCaseItem(category_id="power-cooling", option_id="psu-2400", qty=2,
                        rationale="Headroom for two 500 W processors and 40 memory modules."),
        ],
        outcomes=[
            Stat(label="Accesses crossing the link", value="2.5% after tiering (twin's model)"),
            Stat(label="Bandwidth of the cold tier", value="about a tenth of the DIMM tier (link arithmetic, Gen5 assumed)"),
            Stat(label="Queries that wait on storage", value="None"),
        ],
    ),
]
