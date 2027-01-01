"""What the Mixed Use drive twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Flash inside either drive, in gigabytes. Worked out from the sizes on sale, not read.
FLASH_GB = 4096
#: What each drive shows, in gigabytes, and what its maker lets it be written with, in terabytes.
LABEL_GB = {"read": 3840, "mixed": 3200}
RATED_TB = {"read": 7008, "mixed": 17520}
#: Full writes a day for five years, as the maker counts them.
WRITES_A_DAY = {"read": 1, "mixed": 3}
RATED_YEARS = 5
#: The story: a database, what it grows to, a photo archive, and how long the server is kept.
DATABASE_GB, DATABASE_TB_A_DAY = 3000, 8
GROWN_GB = 3300
ARCHIVE_GB, ARCHIVE_TB_A_DAY = 3300, 0.1
SERVER_YEARS = 5

_BRIEF = ("KIOXIA, SSD solutions for Dell, product brief", "https://americas.kioxia.com/en-ca/business/resources/product-brief/dell-oem.html")
_COMPARE = ("KIOXIA CM7 performance brief, mixed-use against read-intensive",
            "https://americas.kioxia.com/content/dam/kioxia/en-us/business/ssd/enterprise-ssd/asset/KIOXIA_CM7_DL385_VM_MUvsRI_Performance_Brief.pdf")
_FAQ = ("Dell support, Solid state drive (SSD) FAQ", "https://www.dell.com/support/kbdoc/en-us/000137759/solid-state-drive-ssd-faq")
_READ = ("Dell 3.84TB SSD, Read Intensive", "https://www.dell.com/en-us/shop/p/APD/345-BFRG/")
_MIXED = ("Dell 3.2TB Data Center NVMe Mixed Use AG Drive E3s Gen5",
          "https://www.dell.com/en-in/shop/dell-32tb-data-center-nvme-mixed-use-ag-drive-e3s-gen5-with-carrier/apd/345-bkfp/storage-drives-media")
_BLOG = ("Enterasource, SSD endurance: DWPD vs TBW", "https://enterasource.com/blog/ssd-endurance-dwpd-vs-tbw")

FACTS = [
    from_other("KIOXIA's CM7 for Dell servers: Read Intensive with 3,840 GB may be written with 7,008 TB, and Mixed Use with 3,200 GB with 17,520 TB.", *_BRIEF, "2026-12-30"),
    from_other("That is one full write a day for five years against three. The sizes come in pairs, 1.92 and 1.6 TB, 3.84 and 3.2, 7.68 and 6.4, 15.36 and 12.8, and other KIOXIA drives for Dell have the same ones.", *_BRIEF, "2026-12-30"),
    from_dell("Dell sells a drive with 3.84 TB under the name Read Intensive, and gives it one write a day in its title.", *_READ, "2026-12-30"),
    from_dell("Dell lists a drive with 3.2 TB under the name Mixed Use, for the R470, R670, R770, R7725 and other PowerEdge servers. No price stands on the page.", *_MIXED, "2026-12-30"),
    from_dell("Hidden room is a usual thing in flash drives. Dell's own example is a drive that shows 100 GB and has 28 more that it doesn't show.", *_FAQ, "2026-12-30"),
    from_dell("\"The firmware limits writes if a drive is written heavily.\" If a drive would wear out before its warranty ends, it slows the writing down. The article speaks of an older kind of flash. "
              "Dell's warranty for such drives in servers is three years, and with a support contract as long as the server's.", *_FAQ, "2026-12-30"),
    from_other("Of the generation before, the CM6, a reseller writes that both kinds are the same drive, \"the difference being over-provisioning, not different flash\". Over-provisioning means the hidden room.",
               *_BLOG, "2026-12-30"),
    from_other("\"Mixed-use drives are typically more expensive than read-intensive drives.\" In the maker's own test the two were about equally fast.", *_COMPARE, "2026-12-30"),
    worked_out("Both CM7 drives are taken to hold 4,096 GB of flash, the next round size above their labels. The maker doesn't say so. Less 3,840 that leaves 256 GB hidden, and less 3,200 it leaves 896, "
               "three and a half times as much."),
    worked_out("At 8 TB a day, 7,008 TB last 876 days, or 2.4 years, and 17,520 TB last 2,190 days, or 6 years. Over a server's five years, one drive takes up to 3.84 TB a day and the other up to 9.6."),
    illustrative("The database of 3,000 GB that writes 8 TB a day and grows to 3,300, the photo archive that writes 0.1 TB a day, the five years of a server, and the two customers."),
]

#: What was built differently from product_specs/DellMixedUseDrive.md, and why.
CHANGES = [
    "The spec says that Mixed Use costs more. The maker writes it in a brief of its own, so the twin says so. It gives no prices: two dealers' prices were read for older drives, both out of "
    "stock, and they were too far apart to mean anything.",
    "That both drives hold the same 4,096 GB of flash is still worked out and not read. Neither the maker's brief for Dell, its performance brief nor a test report says it. The page marks it.",
    "The spec's drive that is dead after two and a half years became one that has used up what its maker allows. Dell writes that such drives slow down first.",
    "Whether 640 GB left empty on the larger drive do the same job isn't settled. It should wear more slowly, but the number of writes that the maker allows stays the smaller one, and the page says that.",
    "Dell's shop pages came from stored copies of 3 December and 6 November 2026.",
]
