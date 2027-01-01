"""What the PowerEdge R9815 twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The sockets. One module to a channel, so there is never a second place to add one.
SLOTS = 16
BYTES_PER_TRANSFER = 8
CORES = 256

#: The two kinds of module: million transfers a second, and the largest size Dell lists.
BIG_MTS, BIG_GB = 8_000, 256
FAST_MTS, FAST_GB = 12_800, 128
#: The fast size that Dell lists without a footnote about availability.
FAST_SMALL_GB = 64

#: The story's own numbers, invented for it.
DATA_TB = 3.0
OFTEN_TB = 1.5
DRIVES_GBPS = 100

_PRODUCT = ("PowerEdge R9815 product page", "https://www.dell.com/en-us/shop/ipovw/poweredge-r9815")
_NOTE = ("Dell Info Hub, PowerEdge R9815 technical note",
         "https://www.dell.com/en-us/infohub/articles/refresh-14th-generation-poweredge-fleets-at-13-1-or-better-with-the-poweredge-r9815-technical-note")
_MEMORY = ("PowerEdge R9815 Installation and Service Manual, System memory guidelines",
           "https://www.dell.com/support/manuals/en-gb/poweredge-r9815/r9815_ism/system-memory-guidelines?guid=guid-cdcb7b7e-7d3f-453b-aa01-3d5aa0d2a65b&lang=en-us")
_RULES = ("PowerEdge R9815 Installation and Service Manual, General memory module installation guidelines",
          "https://www.dell.com/support/manuals/en-gb/poweredge-r9815/r9815_ism/general-memory-module-installation-guidelines?guid=guid-c083cc9e-310d-40ec-a1ff-0a5781bb4a4c&lang=en-us")

FACTS = [
    from_dell("One 6th generation AMD EPYC processor with up to 256 cores. RDIMM up to 4 TB at up to 8,000 MT/s. MRDIMM up to 2 TB at up to 12,800 MT/s.",
              *_PRODUCT, "2026-12-30"),
    from_dell("16 memory channels with one slot on each. RDIMM in 32, 64, 96, 128 and 256 GB. MRDIMM in 64 and 128 GB, and the 128 GB one \"may not be available "
              "at product launch\".", *_MEMORY, "2026-12-30"),
    from_dell("\"DIMM mixing configurations are not supported. All DIMM slots must be populated with the exact same DIMMs.\" 1, 2, 4, 8, 12 or 16 modules.",
              *_RULES, "2026-12-30"),
    from_dell("Peak memory speed 1,024 GB/s with RDIMM and 1,638.4 GB/s with MRDIMM. The article is dated 11 November 2026.", *_NOTE, "2026-12-30"),
    from_dell("2U, up to 16 or 24 E3.S drives of the sixth PCIe generation, up to four fans, two supplies of 800 to 3,200 W, air or liquid cooling. The page "
              "speaks of \"1U compute density\" in another place.", *_PRODUCT, "2026-12-30"),
    from_other("A reseller quoting Dell's manual: in rooms rated for more heat than usual (classes A3 and A4), MRDIMMs and RDIMMs of 96 GB and more are not supported.",
               "Servnet UK, Dell PowerEdge R9815 data sheet", "https://www.servnetuk.com/datasheet/dell-poweredge-r9815", "2026-12-30"),
    worked_out("16 channels x 8 bytes x 8,000 million is 1,024 GB/s, or 4 GB/s for each of 256 cores. At 12,800 it is 1,638.4 GB/s, or 6.4 for each core."),
    worked_out("Every time for a pass is size divided by speed, with both speeds at their peak. Real programs reach less, so these are the shortest times possible. "
               "What the drives must supply is added at the end; nothing is fetched ahead."),
    illustrative("The job with 3 TB of data, the other job that uses 1.5 TB of it all day, and drives that give 100 GB/s together."),
    illustrative("The two customers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerEdgeR9815.md, and why.
CHANGES = [
    "The spec had the rule against mixing the two kinds from memory. Dell's service manual states it for all modules, so it is cited now.",
    "The spec inferred the largest sizes, 256 and 128 GB. The manual lists both, and says the 128 GB MRDIMM may not be available at launch. The twin says so, and "
    "the what-if panel has the 64 GB size, which makes 1 TB.",
    "The product page read on 2026-12-30 also lists a front with 24 drives, which the spec did not have.",
    "The modules are told apart by colour and a reading, not by their height, because the map has no bars inside a row of slots.",
    "Still open: what the memory reaches in practice, and when the 128 GB MRDIMM can be ordered.",
]
