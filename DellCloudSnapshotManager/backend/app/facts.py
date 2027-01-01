"""What the Cloud Snapshot Manager twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, from_other, illustrative, worked_out

#: The example: machines when the plan was made, machines three months later, wrong words, and one team's machines.
AT_FIRST = 300
IN_ALL = 400
MISTYPED = 20
RENAMED = 150
#: The word in the plan, the mistake, and the team's new word.
WORD = "backup"
WRONG = "Backup"
NEW_WORD = "bkp"
#: The plan runs every night at this hour.
RUNS_AT = 2

_PAGE = ("Dell PowerProtect Cloud Snapshot Manager", "https://www.dell.com/en-us/lp/dt/cyber-resilience-powerprotect-cloud-snapshop-manager")
_MANUAL = ("Dell, Cloud Snapshot Manager online help, overview", "https://www.dell.com/support/manuals/en-ca/cloud-snapshot-manager/ted/powerprotect-cloud-snapshot-manager-overview")
_BUG = ("Dell, Cloud Snapshot Manager dashboard reports incorrect totals",
        "https://www.dell.com/support/kbdoc/ar-iq/000197059/cloud-snapshot-manager-dashboard-reports-incorrect-protected-resource-totals")
_PLAN = ("Cloud Snapshot Manager help, Create a protection plan", "https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-704C2303-DCD3-431C-A443-A77BC6DBD702.html")
_TAGS = ("Cloud Snapshot Manager help, Using tags for tag based protection plans", "https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-0052FDD1-9074-4AA3-B703-AE8DF3C38FD7.html")
_REPORTS = ("Cloud Snapshot Manager help, Report management", "https://storage.googleapis.com/csm-html-docs/OnlineHelp/GUID-7CAE7D96-2BA2-4737-8CAE-E04D3A878F47.html")
_AWS = ("Amazon EC2 user guide, Tag your resources", "https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/Using_Tags")
_SHEET = ("Cloud Snapshot Manager data sheet", "https://cdn.blueally.com/sanstorageworks/datasheets/data-protection/dellemc_csm_ds_multicloud.pdf")
_SNAP = ("Amazon, How EBS snapshots work", "https://docs.aws.amazon.com/ebs/latest/userguide/how_snapshots_work.html")

FACTS = [
    from_dell("An online service for the clouds of Amazon, Microsoft and Google. It is part of PowerProtect Data Manager, and there is a free trial of 90 days.", *_PAGE, "2026-12-30"),
    from_dell("Backup and recovery of workloads in several clouds from one screen.", *_MANUAL, "2026-12-30"),
    from_other("A plan can name its machines one by one, or by a tag. \"When a new resource is created with that tag or label, it is automatically assigned to the protection plan.\" It's then saved at the next "
               "scheduled time. This is Dell's own help, on another address.", *_PLAN, "2026-12-30"),
    from_other("On Amazon's cloud the words are \"treated as case sensitive\", and machines without the exact word are left out. On Microsoft's cloud capital letters make no difference.", *_TAGS, "2026-12-30"),
    from_other("Among the reports that can be ordered is one named Unprotected Resources. It \"lists unprotected resources at that point in time when the report is generated\".", *_REPORTS, "2026-12-30"),
    from_other("\"Tag keys and values are case-sensitive.\"", *_AWS, "2026-12-30"),
    from_dell("In 2023 the count of protected and unprotected machines on the start page could be wrong because of capital letters. Only the display was affected, and Dell promised a correction.", *_BUG, "2026-12-30"),
    from_other("Snapshots can also be copied to a Data Domain in the cloud, which stores equal parts only once. Single files can be brought back in all three clouds.", *_SHEET, "2026-12-30"),
    from_other("A snapshot holds the state of a disk \"at a point in time\". On Amazon's cloud the first one contains everything written to the disk, and the next ones only what has changed since the last.", *_SNAP, "2026-12-31"),
    worked_out("300 machines and 100 new ones are 400. Without the 20 mistyped ones 380 are saved, and without the 150 renamed ones 250."),
    illustrative("The 400 machines, the 20 with a wrong word, the 150 of one team, the word \"backup\", the hour of 02:00, and the two customers."),
]

#: What was built differently from product_specs/DellCloudSnapshotManager.md, and why.
CHANGES = [
    "Settled: the service has a report named Unprotected Resources, so the fourth step orders that report and doesn't leave the search to somebody's patience.",
    "Settled: on Amazon's cloud \"Backup\" and \"backup\" are two words, and on Microsoft's they are one. The panel lets the reader compare the two.",
    "The tour asks when a new machine is saved that nobody has told the backup team about. That leads to the signature step. The spec's question about a report without errors is answered in the last step.",
    "Open: what happens to old snapshots of a machine that has fallen out of its plan. The help says only that snapshots are deleted by the plan's rules.",
    "Open: the price. Dell's page names none.",
]
