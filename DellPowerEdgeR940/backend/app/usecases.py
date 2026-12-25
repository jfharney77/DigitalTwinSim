"""One build with the second floor and one without. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("in-memory-erp", "A database that has to fit in memory", "A manufacturer's accounts and orders run in one in-memory database of about four terabytes.",
         ["The database cannot be split over several servers, so it needs one machine with enough memory slots. Twenty-four are not enough and forty-eight are.",
          "In this generation memory slots belong to processors, so the way to get more slots is to get more processors. The second floor is bought as much for its 24 slots as for its "
          "cores."],
         [item("floors", "with-pem", 1, "Forty-eight slots."), item("processors", "platinum-top", 4, "All four the same."), item("memory", "lrdimm-128", 48, "Six terabytes, with room to grow."),
          item("front-storage", "sff-24", 1, "Logs and snapshots."), item("raid", "h740p", 1, "Protects them."), item("boot", "boss-s1", 1, "Leaves the bays."), item("expansion", "fc-32", 2, "Backups to the storage network."),
          item("network", "ndc-10", 1, "Application servers."), item("power", "psu-1600", 2, "Checked with one missing."), item("management", "idrac-enterprise", 1, "It is the most important server they have.")],
         [("Memory slots used", "48 of 48"), ("Servers that hold the database", "1")]),
    case("quiet-pair", "Two processors were enough", "A hospital group looked at the R940 for its records system and then measured it.",
         ["The records system needed one terabyte and forty cores. Two processors and 24 slots hold that. So does a 2U server, for less money and one shelf less.",
          "The build is here because it is a real choice on the order form, and because the honest answer to it is often a smaller machine."],
         [item("floors", "board-only", 1, "Twenty-four slots."), item("processors", "gold-general", 2, "Forty cores."), item("memory", "rdimm-32", 24, "768 GB now; larger modules later."), item("front-storage", "sff-8", 1, "The data is on a storage network."),
          item("raid", "h740p", 1, "Two mirrored volumes."), item("boot", "boss-s1", 1, "Leaves the bays."), item("expansion", "fc-32", 2, "Two fabrics."), item("network", "ndc-10", 1, "Two switches."), item("power", "psu-1600", 2, "Either carries it."),
          item("management", "idrac-enterprise", 1, "Three hospitals.")],
         [("Memory slots used", "24 of 24"), ("Worth comparing with", "a two-processor 2U server")]),
]
