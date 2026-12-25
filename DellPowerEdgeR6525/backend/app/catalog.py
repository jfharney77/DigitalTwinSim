"""What could be ordered into an R6525, as the author knows Dell's published limits."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "Two sockets for AMD EPYC processors.", "2 sockets, up to 64 cores and 280 W each", ["cpu1", "cpu2"],
             option("epyc-32", "EPYC, 24 to 32 cores", "The usual choice.", "Two cores or so for every memory slot."),
             option("epyc-64", "EPYC, 64 cores", "128 cores in one rack unit.", "The hotter models need the better fans and restrict the drive cages.")),
    category("numa", "NUMA nodes per socket", "A firmware setting, not a part. It costs nothing but a restart.", "1, 2 or 4", ["cpu1", "cpu2", "dimm-a1", "dimm-b1"],
             option("nps1", "One node per processor (NPS1)", "The default.", "All eight channels together. Best for one large program, and for anyone who has not measured."),
             option("nps2", "Two nodes per processor (NPS2)", "Halves.", "Four channels each."),
             option("nps4", "Four nodes per processor (NPS4)", "Quarters.", "Two channels each and the shortest trips. Best for many copies of a program, each pinned to its own quarter.")),
    category("memory", "Memory", "Two slots on each of eight channels per processor.", "32 slots, up to 4 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm-16", "Sixteen modules", "One on every channel.", "With quarters, every quarter must have memory on both of its channels, so do not leave any empty."),
             option("rdimm-32", "Thirty-two modules", "Every slot.", "The most memory.")),
    category("front-storage", "Front drives", "Chosen when the server is built.", "10 × 2.5-inch or 4 × 3.5-inch", ["bay", "backplane"],
             option("nvme-10", "10 × 2.5-inch NVMe", "Each wired to a processor.", "The fastest cage."), option("sas-8", "8 × 2.5-inch SAS or SATA", "Behind the PERC.", "The general-purpose cage.")),
    category("raid", "Storage controllers", "Mounted behind the backplane, so it uses no slot.", "1 front controller", ["perc"],
             option("h755", "PERC H755, front", "Hardware RAID with protected cache.", "The module in Dell's photograph."), option("no-raid", "Drives wired to the processors", "No controller.", "Software protects the data.")),
    category("boot", "Boot", "In a slot beside PSU 1.", "One card", ["boss"], option("boss-s2", "BOSS-S2, two M.2 drives", "A hardware mirror for the operating system.", "Reached from the rear.")),
    category("network", "Networking", "An OCP card and two built-in 1 GbE ports.", "One OCP 3.0 card", ["ocp"], option("ocp-25", "OCP 3.0, 2 × 25 GbE", "The usual data ports.", "Uses no slot."),
             option("nic-200", "Riser card, 200 Gb/s", "For clusters.", "One x16 slot. It is close to one of the neighbourhoods and far from the others.")),
    category("power", "Power supplies", "One in each rear corner.", "2 supplies, 800 to 1,400 W", ["psu1", "psu2"], option("psu-1400", "2 × 1,400 W", "Either one carries the full build.", "On separate circuits.")),
    management(C),
]
