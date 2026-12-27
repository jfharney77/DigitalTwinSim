"""Two builds that turn on having one socket. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("nvme-storage", "A fast storage node", "A film studio's editors read enormous files from a small cluster of these.",
         ["The job is moving data from drives to the network. That needs lanes, not arithmetic, so a second processor would be bought only for its connections and "
          "then sit idle and be licensed anyway.",
          "One EPYC gives each of 24 drives its own path and still has room for two fast network cards."],
         [item("processors", "epyc-p", 1, "Enough cores to move data."), item("memory", "rdimm-8", 8, "Every channel once."),
          item("front-storage", "nvme-24", 1, "Ninety-six lanes of storage."), item("raid", "no-raid", 1, "The cluster keeps the copies."),
          item("boot", "boss-s1", 1, "Leaves all 24 bays."), item("network", "nic-100", 2, "The last 32 lanes."),
          item("power", "psu-1100", 2, "Either carries it."), item("management", "idrac-enterprise", 1, "Three sites.")],
         [("Lanes used", "128 of 128"), ("Processors licensed", "1")]),
    case("per-socket-licence", "Software that charges by the socket", "A manufacturer's virtualization licence is priced per processor.",
         ["With the licence counted by the socket, one large processor costs half as much to license as two small ones with the same number of cores.",
          "Check the wording before relying on this. Several vendors now count cores, or charge again above 32 cores, and then the sum changes."],
         [item("processors", "epyc-p", 1, "Many cores on one licence."), item("memory", "rdimm-16", 16, "Virtual machines need memory."),
          item("front-storage", "sas-24", 1, "Ordinary shared storage."), item("raid", "h740p", 1, "Hardware RAID."), item("boot", "boss-s1", 1, "Hypervisor."),
          item("network", "lom-1g", 1, "Management."), item("network", "nic-100", 1, "Everything else."), item("power", "psu-1100", 2, "Either carries it."),
          item("management", "idrac-enterprise", 1, "Remote console.")],
         [("Sockets to license", "1"), ("Memory slots filled", "16 of 16, and no more to be had")]),
]
