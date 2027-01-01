"""What the Data Domain Virtual Edition twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: Dell's plan for the quick disks: this share of the licensed size, for this squeeze.
PLANNED_SHARE = 0.10
PLANNED_SQUEEZE = 10
ALERT_AT = 0.80
DISK_TB = 1

#: The example store.
LICENSED_TB = 100
SQUEEZE = 20
EXTRA_DISKS_TB = 5

#: What the plan amounts to: one part of list for a hundred parts of backup.
LIST_SHARE = PLANNED_SHARE / PLANNED_SQUEEZE
PLANNED_TB = LICENSED_TB * PLANNED_SHARE

_KB = ("Dell KB 000055464, a cloud DDVE may run out of local metadata storage",
       "https://www.dell.com/support/kbdoc/en-us/000055464/data-domain-skydistribuert-atos-data-domain-virtual-edition-ddve-kan-g%C3%A5-tom-for-lagring-av-lokale-metadata?lang=en")
_GUIDE = ("Dell KB 000019845, DD Virtual Edition metadata guidelines",
          "https://www.dell.com/support/kbdoc/en-uk/000019845/data-domain-powerprotect-dd-virtual-edition-ddve-metadata-guidelines")
_SHEET = ("Dell PowerProtect Data Domain Virtual Edition data sheet",
          "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-virtual-edition-datasheet.pdf")

FACTS = [
    from_dell("In a cloud the pieces of data lie in object storage. The list of what belongs where, which Dell calls metadata, lies on block disks.", *_KB, "2026-12-28"),
    from_dell("The disks for the list are planned at 10% of the licensed size, for a squeeze of 10 to 1. For more than that Dell gives no rule.", *_KB, "2026-12-30"),
    from_dell("\"Metadata usage is directly proportional to the deduplication factor.\" Many or old snapshots make it grow as well.", *_KB, "2026-12-30"),
    from_dell("With the disks for the list 100% full the store \"cannot ingest backups\". It may also turn read-only. More disks can be added while it runs.", *_KB, "2026-12-30"),
    from_dell("An alert comes when the list passes 80% of its disks. Dell says to add a disk immediately, to \"always use 1 TB disks\", and to clean once a week.", *_GUIDE, "2026-12-30"),
    from_dell("Up to 256 TB in the large public clouds, in steps of 1 TB. It is sold as a subscription.", *_SHEET, "2026-12-30"),
    worked_out("10% of the licensed size at 10 to 1 is 1 TB of list for every 100 TB of backups saved. So 10 TB of disks last for 1,000 TB saved, and at 20 to 1 those fill "
               "50 of the 100 TB. Dell's pages do not give this 1%, and a real list also grows with the number of files and snapshots."),
    from_other("Amazon reckons with $0.08 per GB and month for its ordinary quick block disk, gp3, in an example.",
               "Amazon, EBS pricing", "https://aws.amazon.com/ebs/pricing", "2026-12-31"),
    from_other("Amazon's object storage costs $0.023 per GB and month for the first 50 TB, in an example of Amazon's own.",
               "Amazon, Live Streaming on AWS, cost example", "https://docs.aws.amazon.com/solutions/latest/live-streaming-on-aws-with-amazon-s3/cost-example-1.html", "2026-12-31"),
    worked_out("0.08 / 0.023 is about 3.5, so the quick disk costs several times as much per TB. Other clouds were not looked up."),
    illustrative("The licence of 100 TB, the squeeze of 20 to 1, the dates, and the two buyers on the use-case page."),
]

#: What was built differently from product_specs/DellDataDomainVirtualEdition.md, and why.
CHANGES = [
    "The spec adds one disk of 5 TB. Dell's guideline says to always use 1 TB disks, so the twin adds five of 1 TB, and the cabinet is drawn as 15 disks of 1 TB.",
    "The spec left open how the list really grows. Dell's article now read says it is directly proportional to the squeeze, which supports the straight 1%, and the page still calls "
    "the 1% worked out.",
    "No cloud prices are shown. The page says only that quick disks are several times dearer, which two of Amazon's own examples bear out.",
]
