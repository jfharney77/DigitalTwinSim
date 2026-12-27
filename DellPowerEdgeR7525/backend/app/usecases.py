"""One build for each side of the trade. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("analytics-node", "Drives and cards everywhere: three links", "A telescope's archive scans huge files, each server on its own share.",
         ["Each processor is given its own half of the drives, its own network card and its own accelerator. The two halves hardly speak, so a slower road between them "
          "costs nothing that anyone can measure.",
          "The lanes saved are what let all four cards in."],
         [item("processors", "epyc-32", 2, "Two halves of a pipeline."), item("links", "xgmi-3", 1, "32 more lanes for devices."), item("memory", "rdimm-16", 16, "Every channel once."),
          item("front-storage", "nvme-24", 1, "Twelve per processor."), item("raid", "no-raid", 1, "The archive keeps copies."), item("expansion", "nic-100", 2, "One per processor."),
          item("expansion", "gpu-300", 2, "One per processor."), item("boot", "boss-s2", 1, "Hot-plug at the rear."), item("network", "ocp-25", 1, "Management."),
          item("power", "psu-1400", 2, "Checked against the cards chosen."), item("management", "idrac-datacenter", 1, "Remote mountain.")],
         [("Lanes for devices", "160"), ("Bandwidth between processors", "three quarters")]),
    case("one-big-database", "One program across both processors: four links", "An airline's booking database uses every core as one machine.",
         ["A single database spreads its memory over both processors, so about half of all memory reads cross between them. That road is the busiest thing in the server.",
          "Here the fourth link is worth more than 32 lanes. The drives are modest and two cards are plenty."],
         [item("processors", "epyc-64", 2, "One program, 128 cores."), item("links", "xgmi-4", 1, "Memory traffic crosses all day."), item("memory", "rdimm-32", 32, "The database lives in memory."),
          item("front-storage", "sas-16", 1, "Logs and backups."), item("raid", "h755", 1, "Protects them."), item("expansion", "nic-100", 2, "Two switches."),
          item("boot", "boss-s2", 1, "No restart to change a drive."), item("network", "ocp-25", 1, "Management."), item("power", "psu-1400", 2, "Either carries it."),
          item("management", "idrac-enterprise", 1, "Two sites.")],
         [("Lanes for devices", "128"), ("Bandwidth between processors", "all of it")]),
]
