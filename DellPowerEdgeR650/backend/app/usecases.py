"""Two builds that spend the three slots differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("san-host", "A database host with every slot full", "A bank's database server needs two networks and local protected drives, in one rack unit.",
         ["The database's main data is on a storage network, so it needs a Fibre Channel card. Its replica in another city needs two fast network cards. That is "
          "three, and three is all there is.",
          "It also keeps its logs on local drives that must survive a failure. That needs a RAID controller, and only because the controller is at the front does "
          "the whole list fit in 1U."],
         [item("processors", "gold-general", 2, "Fewer, faster cores suit licence costs."), item("memory", "rdimm", 16, "Every channel once."),
          item("front-storage", "sas-8", 1, "Logs, mirrored."), item("raid", "h755-front", 1, "Protects them and uses no slot."),
          item("expansion", "nic-100", 2, "Replication on two switches."), item("expansion", "fc-32", 1, "The main data."),
          item("boot", "boss-s2", 1, "No slot, no front bay."), item("network", "ocp-25", 1, "Management and backup."),
          item("power", "psu-1100", 2, "Either carries it."), item("management", "idrac-enterprise", 1, "Two sites, one team.")],
         [("Slots used", "3 of 3"), ("Slots used by RAID", "0"), ("Rack space", "1U")]),
    case("cache-node", "A cache node that needs none of them", "A streaming service caches video on fast drives near its viewers.",
         ["Each node is ten NVMe drives and a network port. The OCP card supplies the port and the boot card slides in beside a power supply, so all three slots "
          "are empty.",
          "That is fine. The slots were never the reason to buy it; the height was."],
         [item("processors", "gold-general", 1, "Moving files is light work."), item("memory", "rdimm", 8, "Every channel of one socket."),
          item("front-storage", "nvme-10", 1, "The cache itself."), item("raid", "hba355i-front", 1, "A lost drive is refilled from the origin."),
          item("boot", "boss-s2", 1, "Leaves all ten bays."), item("network", "ocp-25", 1, "Two ports, no slot."), item("power", "psu-1100", 2, "Either carries it."),
          item("management", "idrac-datacenter", 1, "Hundreds of them, in other people's buildings.")],
         [("Slots used", "0 of 3"), ("Front bays for data", "10")]),
]
