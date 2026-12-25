"""What could be ordered into an R940, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("floors", "Processor floors", "The first question, because it decides the drives and the memory too.", "2 or 4 processors", ["pem", "cpu1", "cpu2", "cpu3", "cpu4"],
             option("board-only", "System board alone", "Two processors and 24 memory slots.", "Dell's overview pairs this with the 8-drive front."),
             option("with-pem", "With the expansion module", "Four processors and 48 memory slots.", "Dell's overview pairs this with the 24-drive front.")),
    category("processors", "Processors", "All of them must be the same model.", "Up to 28 cores and 205 W each", ["cpu1", "cpu2", "cpu3", "cpu4"],
             option("gold-general", "Xeon Gold", "The usual choice.", "Check that the model can work in fours. Some only work in pairs."),
             option("platinum-top", "Xeon Platinum, 28 cores", "112 cores in one machine.", "Usually bought for software that cannot be split across servers.")),
    category("memory", "Memory", "Twelve DDR4 slots per processor on six channels.", "24 slots and 3 TB, or 48 slots and 6 TB", ["dimm-1a", "dimm-2a", "dimm-3a", "dimm-4a"],
             option("rdimm-32", "32 GB modules", "Common in this generation.", "48 of them make 1.5 TB."), option("lrdimm-128", "128 GB modules", "The largest.", "48 of them make 6 TB."),
             option("nvdimm", "NVDIMM-N modules", "Memory that survives a power cut.", "Needs the battery behind the drive bay.")),
    category("front-storage", "Front drives", "Tied to the number of processors.", "8 or 24 × 2.5-inch", ["bay", "backplane", "expander"],
             option("sff-8", "8 × 2.5-inch", "With two processors.", "Enough when the data is on a storage network."), option("sff-24", "24 × 2.5-inch", "With four processors.", "The expander board lets one controller reach them all.")),
    category("raid", "Storage controllers", "On a connector of its own.", "1 internal card", ["perc"], option("h740p", "PERC H740P", "Hardware RAID with protected cache.", "The usual choice.")),
    category("boot", "Boot", "On a card under the lid.", "One card", ["boss"], option("boss-s1", "BOSS card, two M.2 drives", "A hardware mirror for the operating system.", "Changing a drive means opening the server.")),
    category("network", "Networking", "A daughter card on its own riser.", "One daughter card", ["ndc"], option("ndc-10", "Daughter card, 4 × 10 GbE", "The usual ports.", "Uses no slot.")),
    category("expansion", "Card slots", "Two risers, one on each side.", "Up to 13 PCIe Gen3 slots", ["riser-left", "riser-right"], option("fc-32", "Fibre Channel adapter, 32 Gb/s", "To a storage network.", "Two, on two fabrics, is the usual pair.")),
    category("power", "Power supplies", "One in each rear corner.", "2 supplies, 1,100 to 2,400 W", ["psu1", "psu2"], option("psu-1600", "2 × 1,600 W", "Either one carries a typical four-processor build.", "On separate circuits.")),
    management(C),
]
