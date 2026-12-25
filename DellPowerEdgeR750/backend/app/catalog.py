"""What can be ordered into an R750. Limits are Dell's published figures as the
author knows them; ``sources.json`` records that they were not opened again."""

from __future__ import annotations

from twinkit.poweredge import category, management, option

from .machine import C

CATALOG = [
    category("processors", "Processors", "One or two 3rd-generation Xeon Scalable processors. The second socket brings half the "
             "memory slots and some of the risers with it.", "2 sockets, up to 40 cores and 270 W each", ["cpu1", "cpu2"],
             option("gold-general", "Xeon Gold, 16 to 32 cores", "The usual choice for virtual machines and databases.",
                    "Enough cores to keep 32 memory slots busy, at a wattage the standard fans can cool."),
             option("platinum-top", "Xeon Platinum, up to 40 cores", "The most cores the socket takes, at up to 270 W.",
                    "Bought when software is limited by cores rather than by licence cost. High wattages need the better fans and "
                    "heat sinks, and Dell's thermal tables limit which drives and cards may go with them."),
             option("single-socket", "One processor", "Half the machine, for half the price of processors.",
                    "Sixteen memory slots and the risers wired to socket 2 stay dead until a second processor is fitted.")),
    category("memory", "Memory", "Sixteen DDR4 slots per processor, two on each of eight channels, at up to 3,200 MT/s.",
             "32 slots, up to 8 TB", ["dimm-a1", "dimm-a2", "dimm-b1", "dimm-b2"],
             option("rdimm", "Registered modules (RDIMM)", "The standard server memory module.",
                    "Fill one slot on every channel first: eight modules per processor give full bandwidth."),
             option("lrdimm", "Load-reduced modules (LRDIMM)", "The larger sizes, for the most capacity.",
                    "Buffers the signals so bigger modules can be used in every slot. Chosen for very large databases."),
             option("pmem", "Intel Optane persistent memory 200", "Slower, larger, and keeps its contents without power.",
                    "Shares channels with ordinary memory. Intel has ended the product line, so it matters mostly for servers "
                    "already built around it.")),
    category("front-storage", "Front drives", "The front cage is chosen when the server is built and cannot be swapped later.",
             "24 × 2.5-inch or 12 × 3.5-inch", ["bay", "backplane"],
             option("nvme-24", "24 × 2.5-inch NVMe", "The fastest cage, wired to processor lanes.",
                    "Every drive gets a direct path to a processor. Uses most of the PCIe lanes the risers would otherwise have."),
             option("sas-16", "16 × 2.5-inch SAS or SATA", "Solid-state or hard drives behind the RAID controller.",
                    "The general-purpose cage: a hardware RAID card looks after all of it."),
             option("lff-12", "12 × 3.5-inch hard drives", "The most capacity for the money.",
                    "Large, slow disks for backups and archives. The denser wall of drives also limits processor wattage.")),
    category("raid", "Storage controllers", "PERC 11 controllers sit at the front beside the backplane and leave the risers free.",
             "One or two controllers", ["perc"],
             option("h755", "PERC H755", "Hardware RAID with a protected cache.",
                    "RAID 5 and 6 with write cache that survives a power cut. The default for SAS and SATA cages."),
             option("hba355i", "HBA355i", "Passes the drives straight through.",
                    "For software that wants to manage raw drives itself, such as vSAN or Ceph.")),
    category("boot", "Boot", "The boot card is this machine's one idea: it opens at the rear and is hot-plug.",
             "One card, two M.2 drives", ["boss"],
             option("boss-s2", "BOSS-S2, two M.2 drives", "A hardware mirror for the operating system, serviced from the rear.",
                    "Keeps the front bays for data. A failed drive is replaced with the server running, which the trace shows."),
             option("boot-front", "Boot from the front drives", "No boot card; the system lives on the data drives.",
                    "Saves the card and spends two front bays and a RAID volume.")),
    category("network", "Networking", "Two 1 GbE ports are built in. Faster ports come on an OCP 3.0 card, which does not use a "
             "riser slot.", "One OCP 3.0 card, plus riser cards", ["ocp", "riser2"],
             option("ocp-25", "OCP 3.0, 2 × 25 GbE", "The usual data connection.", "Two ports to two switches, so either switch can be lost."),
             option("nic-100", "Riser card, 2 × 100 GbE", "For storage traffic or very busy hosts.",
                    "A Gen4 x16 slot carries about 200 Gb/s, so both ports can run flat out.")),
    category("power", "Power supplies", "Two hot-swap supplies, one in each rear corner under a riser.", "2 supplies, 800 to 2,400 W",
             ["psu1", "psu2"],
             option("psu-1400", "2 × 1,400 W Platinum", "One of the pair can carry a typical build alone.",
                    "Sized so that a lost supply or a lost circuit changes nothing."),
             option("psu-2400", "2 × 2,400 W Platinum", "For graphics cards and 270 W processors.",
                    "Needs a 200 to 240 V circuit to give its full rating.")),
    category("cooling", "Cooling", "Six fans in a row. The grade is chosen by what they have to cool.", "6 fans", ["fan-0", "fan-5", "shroud"],
             option("fans-std", "Standard fans", "Quieter, for modest processors.", "Dell's thermal tables say when they are enough."),
             option("fans-hpr", "High-performance fans", "Needed for hot processors and graphics cards.",
                    "Move much more air and use much more power doing it.")),
    management(C),
]
