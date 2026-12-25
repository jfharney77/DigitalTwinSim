"""Two builds that turn on the R750's one idea. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("branch-host", "A branch office with no maintenance window",
         "A hospital branch runs its systems on two servers nobody is allowed to stop during the day.",
         ["The branch has two servers and one technician who visits. Its virtual machines can move between the two, but moving them "
          "halves the capacity until they move back, so every shutdown has to be booked weeks ahead.",
          "Boot drives do fail. In this build the operating system is on the BOSS-S2 card, so a failed one is changed from behind "
          "the rack during an ordinary visit. Nothing moves, nothing is booked, and the ledger of time switched off stays at zero."],
         [item("processors", "gold-general", 2, "Two processors, so all 32 memory slots work."),
          item("memory", "rdimm", 16, "One module on every channel gives full bandwidth."),
          item("front-storage", "sas-16", 1, "Room for mirrored and parity volumes."),
          item("raid", "h755", 1, "Hardware RAID, so the site needs no storage expert."),
          item("boot", "boss-s2", 1, "The point of the build: serviced with the server running."),
          item("network", "ocp-25", 1, "Two ports to two switches."),
          item("power", "psu-1400", 2, "Either one carries the server."),
          item("cooling", "fans-std", 6, "Enough for these processors."),
          item("management", "idrac-enterprise", 1, "The technician is usually somewhere else.")],
         [("Server off for a boot-drive swap", "0 s"), ("Copies of the operating system", "2"), ("Front bays left for data", "16")]),
    case("nvme-database", "A database that fills the front with NVMe",
         "An online shop's order database wants every front bay for data and cannot restart in December.",
         ["The database is limited by storage delay, so the build uses 24 NVMe drives wired to processor lanes. Booting from two of "
          "them would cost capacity and tie the operating system to the data.",
          "The boot card keeps the two apart. If a boot drive fails in the busiest week, it is replaced from the rear while orders "
          "keep arriving."],
         [item("processors", "platinum-top", 2, "The database can use the cores."),
          item("memory", "lrdimm", 32, "Most of the working set stays in memory."),
          item("front-storage", "nvme-24", 1, "The shortest path from drive to processor."),
          item("raid", "hba355i", 1, "The database replicates its own data."),
          item("boot", "boss-s2", 1, "Leaves all 24 bays to the database."),
          item("network", "nic-100", 1, "Replication to the second site."),
          item("power", "psu-2400", 2, "Hot processors and full drives on one supply if need be."),
          item("cooling", "fans-hpr", 6, "Required at this wattage."),
          item("management", "idrac-datacenter", 1, "Streams temperatures during the peak.")],
         [("Front bays for data", "24"), ("Server off for a boot-drive swap", "0 s"), ("Memory slots filled", "32")]),
]
