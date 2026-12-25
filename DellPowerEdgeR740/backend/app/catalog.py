"""What could be ordered into an R740. Limits are Dell's published figures as the
author knows them, not opened again for this twin."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "One or two Xeon Scalable processors of the first or second generation.", "2 sockets, up to 28 cores and 205 W each",
             ["cpu1", "cpu2"],
             option("gold-general", "Xeon Gold, 12 to 24 cores", "The usual choice for virtual machines.", "Six memory channels each, so the best results come from filling memory in sixes."),
             option("platinum-top", "Xeon Platinum, up to 28 cores", "The most cores the socket takes.", "At 205 W it needs the better heat sinks and fans, and limits which cards may go beside it.")),
    category("memory", "Memory", "Twelve DDR4 slots per processor, two on each of six channels, at up to 2,933 MT/s.", "24 slots, up to 3 TB",
             ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm", "Registered modules (RDIMM)", "The standard server memory module.", "Six per processor fills every channel once."),
             option("lrdimm", "Load-reduced modules (LRDIMM)", "Larger modules for the most capacity.", "Used when every slot must hold a big module."),
             option("nvdimm", "NVDIMM-N", "Memory that keeps its contents through a power cut.", "Needs the separate battery Dell shows in its second picture of this machine.")),
    category("front-storage", "Front drives", "The cage is chosen when the server is built.", "16 × 2.5-inch or 8 × 3.5-inch", ["bay", "backplane", "expander"],
             option("sff-16", "16 × 2.5-inch", "Solid-state or hard drives, SAS or SATA.", "The general-purpose cage."),
             option("lff-8", "8 × 3.5-inch", "Large, slow drives.", "For more of them, the R740xd exists.")),
    category("raid", "Storage controllers", "The PERC has its own connector on the board, so it does not use a riser slot.", "1 internal controller", ["perc"],
             option("h740p", "PERC H740P", "Hardware RAID with 8 GB of protected cache.", "RAID 5 and 6 for databases and file servers."),
             option("hba330", "HBA330", "Passes the drives straight through.", "For software-defined storage.")),
    category("boot", "Boot", "The boot card is an ordinary PCIe card under the lid.", "One card, two M.2 drives", ["boss"],
             option("boss-s1", "BOSS card, two M.2 drives", "A hardware mirror for the operating system.", "Survives one failure. Replacing the failed drive needs the server off, which is what this twin measures."),
             option("idsdm", "Two mirrored SD cards (IDSDM)", "An older way to boot a hypervisor.", "Cheap and slow; hypervisor makers have since moved away from SD cards.")),
    category("network", "Networking", "The built-in ports are on a swappable daughter card.", "One daughter card, plus riser cards", ["ndc"],
             option("ndc-10", "Daughter card, 4 × 10 GbE", "The usual choice in its day.", "Does not use a riser slot."),
             option("ndc-25", "Daughter card, 2 × 25 GbE", "Faster ports in the same place.", "Two ports to two switches.")),
    category("power", "Power supplies", "Both supplies sit side by side in one rear corner. From the R750 on there is one in each corner.", "2 supplies, 495 to 2,400 W",
             ["psu-outer", "psu-inner"],
             option("psu-750", "2 × 750 W Platinum", "Enough for a typical build.", "Either one carries the server."),
             option("psu-1600", "2 × 1,600 W Platinum", "For graphics cards.", "Wants a 200 to 240 V circuit.")),
    category("cooling", "Cooling", "Six fans in a row behind the drives.", "6 fans", ["fan-0", "fan-5"],
             option("fans-std", "Standard fans", "For most processors.", "Dell's thermal tables say when they are enough."),
             option("fans-hpr", "High-performance fans", "For 205 W processors and graphics cards.", "More air, more noise, more watts.")),
    management(C),
]
