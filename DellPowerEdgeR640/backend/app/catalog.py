"""What could be ordered into an R640, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "The same sockets as the R740.", "2 sockets, up to 28 cores and 205 W each", ["cpu1", "cpu2"],
             option("gold-general", "Xeon Gold, 12 to 24 cores", "The usual choice.", "Cool enough for the standard fans."),
             option("platinum-top", "Xeon Platinum, up to 28 cores", "The most cores in 1U.", "205 W in a thin chassis limits which drives may be fitted.")),
    category("memory", "Memory", "Twelve DDR4 slots per processor on six channels, the same as the 2U server.", "24 slots, up to 3 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm", "Registered modules (RDIMM)", "The standard server memory module.", "Six per processor fills every channel once."),
             option("lrdimm", "Load-reduced modules (LRDIMM)", "Larger modules.", "For the most memory in one rack unit.")),
    category("drives", "Drives", "Small drives at the front, with two more possible at the rear.", "10 front, 2 rear", ["bay", "rear-drives"],
             option("front-10", "Front: 10 × 2.5-inch", "Solid-state drives, some of them NVMe.", "The usual cage."),
             option("front-4", "Front: 4 × 3.5-inch", "Four large disks.", "All the height a 1U front can offer."),
             option("rear-2", "Rear: 2 × 2.5-inch", "Two more drives at the back.", "Takes space the card slots could use.")),
    category("raid", "Storage controllers", "In its own connector on the board, so it does not use one of the three slots.", "1 internal controller", ["perc"],
             option("h740p", "PERC H740P", "Hardware RAID with protected cache.", "For databases and file servers."),
             option("hba330", "HBA330", "Passes the drives straight through.", "For cluster software.")),
    category("expansion", "Card slots", "This is what the height costs.", "Up to 3 PCIe Gen3 slots", ["riser1"],
             option("slots-3", "Three low-profile slots", "The most cards it can take.", "No rear drives in this build."),
             option("slots-1", "One full-height slot", "Leaves room for the rear drives.", "The build in Dell's photograph.")),
    category("network", "Networking", "On a swappable daughter card, so it does not use a slot either.", "One daughter card", ["ndc"],
             option("ndc-25", "Daughter card, 2 × 25 GbE", "Two ports to two switches.", "The usual choice.")),
    category("power", "Power supplies", "Two hot-swap supplies side by side.", "2 supplies, 495 to 1,600 W", ["psu-a", "psu-b"],
             option("psu-750", "2 × 750 W Platinum", "Either one carries the server.", "On two separate circuits.")),
    management(C),
]
