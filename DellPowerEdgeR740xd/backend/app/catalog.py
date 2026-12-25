"""What could be ordered into an R740xd, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "The same sockets as the R740, with a lower wattage limit when the mid tray is fitted.", "2 sockets", ["cpu1", "cpu2"],
             option("silver-storage", "Xeon Silver, 8 to 16 cores", "Enough for a storage server.", "Low wattage, so it fits under the mid tray's low heat sinks."),
             option("gold-general", "Xeon Gold, up to 28 cores", "For all-flash builds with work of their own.", "The hotter models rule out the mid tray.")),
    category("memory", "Memory", "Twelve DDR4 slots per processor on six channels.", "24 slots, up to 3 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm", "Registered modules (RDIMM)", "The standard server memory module.", "Storage software uses it as cache."),
             option("lrdimm", "Load-reduced modules (LRDIMM)", "Larger modules.", "For the largest caches.")),
    category("drives", "Drive locations", "Three places, bought separately, and each costs something different.", "18 × 3.5-inch, or 24 × 2.5-inch at the front",
             ["bay", "mid-tray", "rear-drives"],
             option("front-12", "Front: 12 × 3.5-inch", "The coolest place.", "Hot-swap from the cold aisle."),
             option("mid-4", "Middle: 4 × 3.5-inch", "On a tray over the processors.", "Lower heat sinks, a processor wattage limit, and service with the lid off."),
             option("rear-2", "Rear: 2 × 3.5-inch", "In a cage where cards would go.", "Hot-swap from the hot aisle; gives up riser space."),
             option("front-24-nvme", "Front: 24 × 2.5-inch NVMe", "The all-flash alternative.", "Much faster and holds less than eighteen large disks.")),
    category("raid", "Storage controllers", "One controller reaches every location through the expander.", "1 internal controller", ["perc", "expander"],
             option("h740p", "PERC H740P", "Hardware RAID with 8 GB of protected cache.", "RAID 6 across many large drives."),
             option("hba330", "HBA330", "Passes the drives straight through.", "For software such as Ceph.")),
    category("boot", "Boot", "A card under the lid, so no large bay is spent on the operating system.", "One card", ["boss"],
             option("boss-s1", "BOSS card, two M.2 drives", "A hardware mirror for the operating system.", "Keeps all eighteen bays for data.")),
    category("network", "Networking", "On a swappable daughter card.", "One daughter card", ["ndc"],
             option("ndc-25", "Daughter card, 2 × 25 GbE", "Two ports to two switches.", "Eighteen hard disks together can fill about one of them."),
             option("ndc-10", "Daughter card, 4 × 10 GbE", "The older choice.", "Enough for a backup target.")),
    category("power", "Power supplies", "Two hot-swap supplies in one rear corner.", "2 supplies, 495 to 2,400 W", ["psu-outer", "psu-inner"],
             option("psu-1100", "2 × 1,100 W Platinum", "Covers the current all the disks draw as they start.", "Either one carries the server.")),
    management(C),
]
