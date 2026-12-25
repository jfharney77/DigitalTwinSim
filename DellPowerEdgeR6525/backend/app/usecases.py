"""One build that wants quarters and one that does not. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("weather-model", "A weather model in eight pieces", "A forecasting service runs one map as eight tiles on each server.",
         ["The program was built to run as many copies, each working on its own tile and swapping edges with its neighbours. That fits quarters exactly: eight copies, eight "
          "neighbourhoods, and each has its memory next door.",
          "The setting is worth testing and easy to undo. It takes two restarts to compare."],
         [item("processors", "epyc-64", 2, "Sixteen cores for each tile."), item("numa", "nps4", 1, "One tile to a quarter."), item("memory", "rdimm-16", 16, "Every channel, so every quarter has both of its own."),
          item("front-storage", "nvme-10", 1, "Forecast output."), item("raid", "no-raid", 1, "Results are copied off."), item("boot", "boss-s2", 1, "Apart from the data."),
          item("network", "nic-200", 1, "Edges are swapped between servers."), item("power", "psu-1400", 2, "Either carries it."), item("management", "idrac-datacenter", 1, "Many identical nodes.")],
         [("Copies per server", "8"), ("Channels for each copy", "2, all local")]),
    case("one-database", "One database that wants all of it", "A shipping company's tracking database is a single large program.",
         ["One program with hundreds of threads touches all its memory. With quarters, most of what a thread wants would be outside its own borders, and the operating system would "
          "have eight small pools to juggle.",
          "It stays at the default. Most servers should, unless someone has measured."],
         [item("processors", "epyc-32", 2, "Licences count cores."), item("numa", "nps1", 1, "The default, on purpose."), item("memory", "rdimm-32", 32, "Keep the working set in memory."),
          item("front-storage", "sas-8", 1, "Mirrored volumes."), item("raid", "h755", 1, "Hardware RAID."), item("boot", "boss-s2", 1, "Apart from the data."), item("network", "ocp-25", 1, "Two switches."),
          item("power", "psu-1400", 2, "Either carries it."), item("management", "idrac-enterprise", 1, "Two sites.")],
         [("Bandwidth for the one program", "all eight channels of each processor"), ("Restarts spent tuning", "none")]),
]
