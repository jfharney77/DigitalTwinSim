"""What can be ordered into an R660, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "The same sockets as the 2U R760, up to 350 W each.", "2 sockets, up to 64 cores", ["cpu1", "cpu2"],
             option("gold-general", "Xeon Gold, 16 to 32 cores", "The usual choice, 150 to 250 W.", "Half the heat of the top models, and far easier to cool in 1U."),
             option("platinum-350", "Xeon Platinum, 350 W", "The most cores and the most heat.", "Needs the high-performance fans and tall heat sinks, and limits drives and room temperature.")),
    category("memory", "Memory", "Sixteen DDR5 slots per processor on eight channels.", "32 slots, up to 8 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm-32", "RDIMM, one per channel", "Sixteen modules, full speed.", "The second module on a channel lowers the speed."),
             option("rdimm-64", "RDIMM, two per channel", "All 32 slots.", "More memory at a lower speed, and more watts.")),
    category("front-storage", "Front drives", "Chosen when the server is built.", "10 × 2.5-inch, or E3.S", ["bay", "backplane"],
             option("nvme-10", "10 × 2.5-inch NVMe", "Fast flash in the familiar shape.", "Stands in front of the fans and warms their air."),
             option("e3s", "E3.S flash drives", "A newer, thinner shape on PCIe Gen5.", "More drives across a 1U front, with better airflow between them.")),
    category("raid", "Storage controllers", "Mounted at the front.", "1 front controller", ["perc"],
             option("h965i", "PERC H965i, front", "Hardware RAID for NVMe and SAS.", "Uses no riser slot."),
             option("no-raid", "Drives wired to the processors", "No controller.", "For software that protects its own data.")),
    category("boot", "Boot", "At the rear beside PSU 1, hot-plug.", "One card, two NVMe drives", ["boss"],
             option("boss-n1", "BOSS-N1, two NVMe drives", "A hardware mirror for the operating system.", "Replaced from the rear with the server running.")),
    category("network", "Networking", "An OCP card and an optional LOM card, neither in a riser slot.", "One OCP 3.0 card", ["ocp", "lom"],
             option("ocp-25", "OCP 3.0, 2 × 25 GbE", "The usual data ports.", "Two ports to two switches."),
             option("ocp-100", "OCP 3.0, 2 × 100 GbE", "Faster ports in the same place.", "Another warm part at the rear.")),
    category("cooling", "Cooling", "The question this machine raises.", "8 fans in 4 modules", ["fan-0", "fan-3", "shroud"],
             option("fans-std", "Standard fans", "For moderate processors.", "Dell's thermal tables set the limit."),
             option("fans-hpr", "High-performance fans", "Required for the hottest processors.", "Much more air, for much more power and noise."),
             option("dlc", "Direct liquid cooling", "Cold plates on the processors.", "Takes the processors' heat out in water. The fans still cool everything else.")),
    category("power", "Power supplies", "One in each rear corner.", "2 supplies, 800 to 1,800 W", ["psu1", "psu2"],
             option("psu-1400", "2 × 1,400 W", "One carries the flat-out build in the trace.", "With little to spare."),
             option("psu-1100", "2 × 1,100 W", "For moderate processors.", "One of them could not carry the flat-out build.")),
    management(C),
]
