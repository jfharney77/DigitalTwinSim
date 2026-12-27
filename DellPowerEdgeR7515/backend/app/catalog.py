"""What could be ordered into an R7515, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "One socket, and only one.", "1 socket, up to 64 cores", ["cpu1"],
             option("epyc-p", "EPYC \"P\" models, 16 to 64 cores", "Cheaper models that only work alone.", "AMD sells some models for one-socket servers at a lower price. This is the machine they were made for."),
             option("epyc-f", "EPYC high-frequency models", "Fewer, faster cores.", "For software licensed by the core.")),
    category("memory", "Memory", "Sixteen DDR4 slots, two on each of eight channels, at up to 3,200 MT/s.", "16 slots, up to 2 TB", ["dimm-far", "dimm-near"],
             option("rdimm-8", "Eight modules", "One on every channel, for full speed.", "The second module on a channel lowers the speed."),
             option("rdimm-16", "Sixteen modules", "Every slot.", "The most memory this machine can have.")),
    category("front-storage", "Front drives", "Chosen when the server is built.", "24 × 2.5-inch or 12 × 3.5-inch", ["bay", "backplane"],
             option("nvme-24", "24 × 2.5-inch NVMe", "Each wired to the processor.", "Takes 96 of the 128 lanes, as the trace shows."),
             option("sas-24", "24 × 2.5-inch SAS or SATA", "Behind the PERC.", "Uses very few lanes and leaves the rest for cards."),
             option("lff-12", "12 × 3.5-inch", "Large, slow disks.", "For capacity.")),
    category("raid", "Storage controllers", "A small internal card.", "1 internal controller", ["perc"],
             option("h740p", "PERC H740P Mini", "Hardware RAID with protected cache.", "For SAS and SATA drives."),
             option("no-raid", "Drives wired to the processor", "No controller.", "Software protects the data.")),
    category("boot", "Boot", "On a card under the lid.", "One card", ["boss"], option("boss-s1", "BOSS card, two M.2 drives", "A hardware mirror for the operating system.", "Replacing a drive needs the server off.")),
    category("network", "Networking", "Built-in ports on the LOM card, faster ones on the riser.", "One LOM card, plus riser cards", ["lom", "riser1"],
             option("lom-1g", "LOM card, 2 × 1 GbE", "For management and light work.", "Always there."),
             option("nic-100", "Riser card, 2 × 100 GbE", "A full x16 card.", "Lets 24 fast drives be useful to other machines.")),
    category("power", "Power supplies", "Two hot-swap supplies in one cage.", "2 supplies, 750 to 1,600 W", ["psu-a", "psu-b"],
             option("psu-1100", "2 × 1,100 W", "Either one carries the full build.", "On separate circuits.")),
    management(C),
]
