"""What the PowerFlex for Public Cloud twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

ZONES = 3
SERVERS_PER_ZONE = 2
#: One i3en.12xlarge server: four drives of 7.5 TB.
DRIVES, DRIVE_TB = 4, 7.5
SERVER_TB = DRIVES * DRIVE_TB
COPIES = 2
#: Dell's measured rate for four servers making up for a lost zone.
REBUILD_MB_S = 5439
#: The data in the story.
DATA_TB = 60

_SHOP = ("Dell PowerFlex for Public Cloud, product page",
         "https://www.dell.com/en-us/shop/data-storage/block-storage/sl/dell-powerflex-for-public-cloud")
_DESIGN = ("Dell design paper, APEX Block Storage for AWS", "https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws")
_PERF = ("Dell, Performance results for PowerFlex Cloud for AWS",
         "https://www.dell.com/en-us/infohub/articles/performance-results-for-dell-powerflex-cloud-for-aws")
_SQL = ("Dell, SQL Server 2022 with Multi-AZ Resiliency",
        "https://www.dell.com/en-us/infohub/articles/dell-apex-block-storage-for-aws-microsoft-sql-server-2022-on-linux-with-multi-az-resiliency")
_SPARE = ("Dell, PowerFlex: How to Calculate Spare Capacity", "https://www.dell.com/support/kbdoc/en-us/000219120")
_SHEET5 = ("Dell PowerFlex 5.0 specification sheet",
           "https://www.delltechnologies.com/asset/en-uk/products/storage/technical-support/powerflex-5-0-specification-sheet.pdf")

FACTS = [
    from_dell("Sold for AWS and Microsoft Azure, \"with single and multi-AZ configurations\". An AZ is an availability zone.", *_SHOP, "2026-12-30"),
    from_dell("\"Two mirrored copies of each block of data\". Over several zones it needs \"a minimum of six\" storage servers, added three at a time, and each zone is one fault set, "
              "so that a lost zone takes no block's last copy. \"If one AZ is down, the cluster is still fully operational.\"", *_DESIGN, "2026-12-30"),
    from_dell("There has to be \"enough space\" kept free \"for rebuilding the largest node or fault set in case of failure\". An i3en.12xlarge server has four 7.5 TB drives, "
              "and what is on them doesn't outlive a shutdown.", *_DESIGN, "2026-12-30"),
    from_dell("Dell's test of a lost zone: six storage servers in three zones, two of them shut down. The other four rebuilt at 5,439 MB/s on average. The paper is from "
              "September 2026 and still describes copies. A small read took about 0.2 thousandths of a second in one zone and 0.6 over three. Servers with the cloud's own disks rebuilt at "
              "less than 2,000 MB/s.", *_PERF, "2026-12-30"),
    from_dell("Dell switched off the storage servers of one zone under a running database. Its speed showed \"a temporary dip\" and came back.", *_SQL, "2026-12-30"),
    from_dell("The share to keep empty is what may be lost divided by the whole, in whole percent: one third becomes 34%. The twin uses a plain third.", *_SPARE, "2026-12-30"),
    from_dell("PowerFlex 5.0 protects data with parity, 2+2 or 8+2, and not with two copies. Its sheet says that it can be deployed in the cloud and gives no zones.", *_SHEET5, "2026-12-30"),
    worked_out("Six servers of 30 TB are 180 TB, 60 to a zone. One zone's worth stays empty, and the other 120 hold two copies of 60 TB. A lost zone takes 40 TB of copies with it. "
               "At 5,439 MB/s they are written again in about 2 hours and 3 minutes."),
    from_other("AWS charges for traffic between zones, $0.01 a gigabyte in each direction when this was read. The twin does not add it up.",
               "AWS, overview of data transfer costs for common architectures",
               "https://aws.amazon.com/blogs/architecture/overview-of-data-transfer-costs-for-common-architectures", "2026-12-31"),
    illustrative("Data that fills the servers to the last terabyte the empty third allows, blocks of one terabyte, and which zone fails. The two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellPowerFlexPublicCloud.md, and why.
CHANGES = [
    "The spec worried that the cloud version may have moved from copies to parity. Dell's performance paper of September 2026 still describes copies, so the twin does too. Dell also lists cloud "
    "guides for PowerFlex 5, which on premises uses parity. Those guides could not be opened here, so ask Dell which release an offer is for.",
    "Dell's table advises at least 90 TB for this server type, which is three servers, and its text asks for six across zones. Dell's own test of September 2026 used six, and so does the twin.",
    "Whether a zone that returns is filled again without anyone asking is not said outright. Dell writes that the software keeps the load balanced by itself, and the last step leans on that.",
    "The spec's question about how much data fits is answered on the map before the question comes, so another one is asked: what happens if the empty third was filled.",
    "Dell's drawings of the design are not compared, because nobody has looked at them yet.",
]
