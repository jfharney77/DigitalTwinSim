"""What can be ordered into an R650, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "The same choice as the 2U R750.", "2 sockets, up to 40 cores and 270 W each", ["cpu1", "cpu2"],
             option("gold-general", "Xeon Gold, 16 to 32 cores", "The usual choice.", "Cool enough for most drive cages."),
             option("platinum-top", "Xeon Platinum, up to 40 cores", "The most cores in 1U.", "At 270 W in a thin chassis, Dell's thermal tables limit the drives and the room temperature.")),
    category("memory", "Memory", "Sixteen DDR4 slots per processor on eight channels, at up to 3,200 MT/s.", "32 slots, up to 8 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm", "Registered modules (RDIMM)", "The standard server memory module.", "Eight per processor fills every channel once."),
             option("lrdimm", "Load-reduced modules (LRDIMM)", "Larger modules.", "For the most memory in one rack unit.")),
    category("front-storage", "Front drives", "Chosen when the server is built.", "10 × 2.5-inch or 4 × 3.5-inch", ["bay", "backplane"],
             option("nvme-10", "10 × 2.5-inch NVMe", "The fastest cage.", "Wired to processor lanes."),
             option("sas-8", "8 × 2.5-inch SAS or SATA", "Leaves room for the front PERC beside it.", "The build in Dell's photograph has the controller next to the drives."),
             option("lff-4", "4 × 3.5-inch", "Four large disks.", "All a 1U front can hold.")),
    category("raid", "Storage controllers", "Mounted at the front, so it uses none of the three slots.", "1 front controller", ["perc"],
             option("h755-front", "PERC H755, front", "Hardware RAID with protected cache.", "Plugs into the backplane; a cable goes to the board."),
             option("hba355i-front", "HBA355i, front", "Passes the drives straight through.", "For cluster software.")),
    category("expansion", "Card slots", "The scarce thing in a 1U server.", "Up to 3 PCIe Gen4 slots", ["riser2", "riser3"],
             option("nic-100", "Network adapter, 100 GbE", "One slot each.", "Two, on two switches, is the usual pair."),
             option("fc-32", "Fibre Channel adapter, 32 Gb/s", "One slot.", "To a storage network."),
             option("rear-drives", "Two 2.5-inch drives at the rear", "Instead of slots.", "Takes the space of the risers.")),
    category("boot", "Boot", "Rear-access and hot-plug, as in the R750.", "One card, two M.2 drives", ["boss"],
             option("boss-s2", "BOSS-S2, two M.2 drives", "A hardware mirror for the operating system.", "Slides in beside a power supply, so it uses no slot either.")),
    category("network", "Networking", "Two 1 GbE ports are built in and faster ones go on an OCP card.", "One OCP 3.0 card", ["ocp"],
             option("ocp-25", "OCP 3.0, 2 × 25 GbE", "Data ports that use no slot.", "Often enough on its own.")),
    category("power", "Power supplies", "One in each rear corner.", "2 supplies, 800 to 1,400 W", ["psu1", "psu2"],
             option("psu-1100", "2 × 1,100 W Titanium", "Either one carries a typical build.", "On separate circuits.")),
    management(C),
]
