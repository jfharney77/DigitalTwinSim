"""What the SmartFabric Storage Software twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The company drawn here (illustrative).
SERVERS = 60
SYSTEMS = 8
#: Ten of the servers run databases, and two of the systems are meant for them alone.
DB_SERVERS = 10
DB_SYSTEMS = 2
RESTARTED = 5

#: Dell's published limits.
MAX_SYSTEMS_PER_SERVER = 16
MAX_SERVERS_PER_PORT = 64
BASE_LICENCE = 48

_GUIDE = ("SmartFabric Storage Software Deployment Guide",
          "https://www.dell.com/en-us/infohub/articles/smartfabric-storage-software-deployment-guide")
_BLOG = ("Dell, Why Automated Discovery Changes the Game for NVMe/TCP",
         "https://www.dell.com/en-us/blog/why-automated-discovery-changes-the-game-for-nvme-tcp/")
_REVIEW = ("StorageReview, Dell SmartFabric Storage Software Makes PowerStore NVMe/TCP Deployments Easy",
           "https://www.storagereview.com/review/dell-smartfabric-storage-software-makes-powerstore-nvme-tcp-deployments-easy")
_STAS = ("nvme-stas documentation, stacd.conf", "https://nvme-stas.readthedocs.io/en/latest/stacd.conf.html")

FACTS = [
    from_dell("Without a register the same three steps are repeated \"on all hosts for each subsystem\": connect the server to the storage system's address, let the "
              "storage admit the server, and connect to what it offers.", *_BLOG, "2026-12-30"),
    from_dell("The register's answers \"only include subsystems zoned for the querying host\". Dell calls this soft zoning. It also tells servers and storage when "
              "something changes.", *_GUIDE, "2026-12-30"),
    from_dell("Tested limits: a server is told of up to 16 storage systems, and up to 64 servers may use one storage port.", *_GUIDE, "2026-12-30"),
    from_dell("There is one register for each of the two networks. They \"are not synchronized with each other and do not fail over to each other\".", *_GUIDE, "2026-12-30"),
    from_other("A base licence covers 48 end points. The register's own traffic \"does not use the storage data path\".", *_REVIEW, "2026-12-30"),
    from_other("On a Linux server with the open nvme-stas program, a system that disappears from the server's list is disconnected too. That is the default setting, and it "
               "can be switched off.", *_STAS, "2026-12-30"),
    worked_out("60 servers times 8 systems is 480 pairs. With two systems kept for ten servers it is 60 x 6 + 10 x 2 = 380. One connection from each server and each "
               "system makes 68 end points in one network, more than the 48 of the base licence."),
    worked_out("What happens while the register is off follows from the data going another way: servers that are connected carry on, and a server that starts then has nobody "
               "to ask. Dell's guide does not describe it, and some servers may remember their last list."),
    illustrative("The company: 60 servers, 8 storage systems, 10 database servers, and the five servers that start again in the wrong hour."),
]

#: What was built differently from product_specs/DellSmartFabricStorageSoftware.md, and why.
CHANGES = [
    "The tour's question asks how many addresses are typed once the register runs, because the question has to stand directly before the signature step. The spec's own "
    "question, whether the register stops a server that knows the address, is answered in the beat after it.",
    "The spec asked whether leaving a system out of a list also cuts a connection that exists. On a Linux server with nvme-stas it does by default. For other systems it is "
    "still open, and the step says so.",
    "The spec's test that no pair is lost while the register is off holds for servers that keep running. The five that start again lose theirs, as in the spec's own table.",
    "Dell's support page lists versions up to 1.4.6 and a security notice of November 2025, and no end of life was found.",
]
