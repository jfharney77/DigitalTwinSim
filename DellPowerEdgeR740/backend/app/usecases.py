"""Two builds and what the boot card's place means to each. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("cluster-host", "One of eight in a virtual machine cluster",
         "A university runs eight R740s as one cluster, so any of them can be emptied and switched off.",
         ["In a cluster the lost time costs little. The virtual machines move to the other seven servers, the eighth is shut down, and "
          "nobody notices except the technician.",
          "The ledger still counts, because for that time the cluster has seven servers' worth of capacity. If a second one fails "
          "during the repair, the plan has to hold for six."],
         [item("processors", "gold-general", 2, "Cores for many small machines."), item("memory", "rdimm", 12, "One module on every channel."),
          item("front-storage", "sff-16", 1, "Local disks for the cluster."), item("raid", "hba330", 1, "The cluster software manages the drives."),
          item("boot", "boss-s1", 1, "Keeps the front bays for data."), item("network", "ndc-25", 1, "Moving virtual machines needs bandwidth."),
          item("power", "psu-750", 2, "Either carries the server."), item("cooling", "fans-std", 6, "Enough for this build."),
          item("management", "idrac-enterprise", 1, "Remote console for the whole row.")],
         [("Service lost to users", "none, if the others have room"), ("Capacity lost during the repair", "one server in eight")]),
    case("single-server", "One server that does everything",
         "A small clinic has a single R740 for its records, its files and its phones.",
         ["Here there is nowhere to move the work, so the ledger is time the clinic is closed. The repair waits for a night or a Sunday, "
          "and until then the operating system runs on one copy.",
          "That waiting is the real cost. A cold-swap part turns a ten-minute job into a risk that lasts until the next quiet hour."],
         [item("processors", "gold-general", 1, "One processor is plenty."), item("memory", "rdimm", 6, "Every channel of one socket."),
          item("front-storage", "sff-16", 1, "Mirrored and parity volumes."), item("raid", "h740p", 1, "Hardware RAID with protected cache."),
          item("boot", "boss-s1", 1, "Mirrored, but serviced with the server off."), item("network", "ndc-10", 1, "One small office."),
          item("power", "psu-750", 2, "Two circuits, if the building has them."), item("cooling", "fans-std", 6, "Quiet enough for a back room."),
          item("management", "idrac-enterprise", 1, "The technician is in another town.")],
         [("Service lost to users", "everything, until it starts again"), ("Copies of the operating system while waiting", "1")]),
]
