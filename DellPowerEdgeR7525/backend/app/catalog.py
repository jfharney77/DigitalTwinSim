"""What could be ordered into an R7525, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "Two sockets for AMD EPYC processors.", "2 sockets, up to 64 cores and 280 W each", ["cpu1", "cpu2"],
             option("epyc-32", "EPYC, 24 to 32 cores", "The usual choice.", "Balances cores against memory channels."),
             option("epyc-64", "EPYC, 64 cores", "128 cores in one server.", "At up to 280 W each, it needs the better fans and heat sinks.")),
    category("links", "Links between the processors", "The choice this twin is about. It is made with cables when the server is built, along with the drive cage.", "3 or 4 links",
             ["links-a", "links-b"],
             option("xgmi-4", "Four links", "The fastest road between the processors.", "Leaves 128 lanes for devices. The right choice for work that shares memory across both."),
             option("xgmi-3", "Three links", "32 more lanes for devices.", "Leaves 160. The right choice for many drives and cards, each kept to its own processor.")),
    category("memory", "Memory", "Sixteen DDR4 slots per processor on eight channels, at up to 3,200 MT/s.", "32 slots, up to 4 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm-16", "Sixteen modules", "One on every channel, for full speed.", "The second module on a channel lowers the speed."),
             option("rdimm-32", "Thirty-two modules", "Every slot.", "The most memory.")),
    category("front-storage", "Front drives", "Chosen when the server is built.", "24 × 2.5-inch or 12 × 3.5-inch", ["bay", "backplane"],
             option("nvme-24", "24 × 2.5-inch NVMe", "Each wired to a processor.", "Takes 96 lanes."),
             option("sas-16", "16 × 2.5-inch SAS or SATA", "Behind the PERC.", "Uses very few lanes.")),
    category("raid", "Storage controllers", "Mounted at the front.", "1 front controller", ["perc"],
             option("h755", "PERC H755", "Hardware RAID with protected cache.", "For SAS and SATA cages."), option("no-raid", "Drives wired to the processors", "No controller.", "Software protects the data.")),
    category("expansion", "Card slots", "Four risers. How many can be used depends on the lanes.", "Up to 8 PCIe Gen4 slots", ["riser1", "riser2", "riser3", "riser4"],
             option("nic-100", "Network adapter, 100 GbE", "One x16 slot.", "One on each processor keeps traffic local."), option("gpu-300", "Graphics card, 300 W", "Double width, one x16 slot.", "Up to three, with the graphics shroud and a different heat sink.")),
    category("boot", "Boot", "Rear-access and hot-plug.", "One card", ["boss"], option("boss-s2", "BOSS-S2, two M.2 drives", "A hardware mirror for the operating system.", "Replaced from the rear with the server running.")),
    category("network", "Networking", "An OCP card and two built-in 1 GbE ports.", "One OCP 3.0 card", ["ocp"], option("ocp-25", "OCP 3.0, 2 × 25 GbE", "The usual data ports.", "Uses no riser slot.")),
    category("power", "Power supplies", "One in each rear corner.", "2 supplies, 800 to 2,400 W", ["psu1", "psu2"], option("psu-1400", "2 × 1,400 W", "Either one carries a full build without graphics cards.", "On separate circuits.")),
    management(C),
]
