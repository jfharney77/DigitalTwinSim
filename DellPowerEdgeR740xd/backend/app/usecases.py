"""Two builds that use the three locations differently. Illustrative, not quotes."""

from __future__ import annotations

from twinkit.poweredge import case, item

USE_CASES = [
    case("backup-target", "A backup server that fills every bay", "A regional hospital keeps 60 days of nightly backups on one server.",
         ["Backups are written once, in long runs, and rarely read. That suits large, slow disks, and the processors have little to do. So the "
          "price of the middle tray, cooler processors, is one this server was going to pay anyway.",
          "All three locations are filled: eighteen drives in two rack units."],
         [item("processors", "silver-storage", 2, "Low wattage, which the mid tray needs."), item("memory", "rdimm", 12, "Every channel once."),
          item("drives", "front-12", 1, "The easy twelve."), item("drives", "mid-4", 1, "Four more, because the processors are cool."),
          item("drives", "rear-2", 1, "The last two."), item("raid", "h740p", 1, "RAID 6, so two drives may fail."),
          item("boot", "boss-s1", 1, "No bay spent on the system."), item("network", "ndc-25", 1, "The nightly window is short."),
          item("power", "psu-1100", 2, "Enough for eighteen drives starting."), item("management", "idrac-enterprise", 1, "Drive warnings before the night's run.")],
         [("Large drives", "18"), ("Rack space", "2U"), ("Drives that need the lid off to replace", "4")]),
    case("flash-node", "An all-flash node that leaves the middle empty", "A software-defined storage cluster built from fast drives.",
         ["Here the processors work hard, moving data and calculating checksums, so they need their full wattage and their full share of the air. "
          "The middle tray would take both.",
          "The build stops at the front: 24 small NVMe drives, nothing over the processors, nothing at the rear."],
         [item("processors", "gold-general", 2, "The software is hungry."), item("memory", "lrdimm", 24, "Cache for the cluster."),
          item("drives", "front-24-nvme", 1, "All of it at the front, in the coolest air."), item("raid", "hba330", 1, "The cluster protects its own data."),
          item("boot", "boss-s1", 1, "Apart from the data."), item("network", "ndc-25", 1, "The network is the limit."),
          item("power", "psu-1100", 2, "Either carries it."), item("management", "idrac-datacenter", 1, "Many nodes to watch.")],
         [("Drives over the processors", "0"), ("Processor wattage limit from drives", "none")]),
]
