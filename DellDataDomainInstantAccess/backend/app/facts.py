"""What the Data Domain Instant Access twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: Dell's figures: machines that can run out of the store at once, requests a second for all of them, days.
PLACES = 64
REQUESTS = 118_000
DAYS = 7

#: The story. Illustrative.
MACHINES = 80
MOVED_ON_DAY_2 = 20
FORGOTTEN = 5

_READ = "2026-12-30"
_PAPER = ("Dell Info Hub, PowerProtect Data Manager: Virtual Machine Backup and Recovery",
          "https://www.dell.com/en-us/infohub/articles/powerprotect-data-manager-virtual-machine-backup-and-recovery-1")
_SHEET = ("Dell PowerProtect Data Domain family data sheet",
          "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf")
_OLD_SHEET = ("Dell EMC PowerProtect DD series data sheet H17926",
              "https://www.delltechnologies.com/asset/en-sg/products/data-protection/technical-support/h17926-dellemc-powerprotect-dd-ds.pdf")
_MANAGE = ("PowerProtect Data Manager 19.16, Manage and monitor Instant Access sessions",
           "https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.16_virtual_machines_ug/manage-and-monitor-instant-access-sessions?guid=guid-141e1140-e1b6-4ad2-a31a-cd24f158bc9f&lang=en-us")
_MIGRATE = ("PowerProtect Data Manager 19.16, Migrate an Instant Access session",
            "https://www.dell.com/support/manuals/en-us/enterprise-copy-data-management/pp-dm_19.16_virtual_machines_ug/migrate-an-instant-access-session?guid=guid-4d648c60-e671-4851-9e65-dee6c3dc825f&lang=en-us")
_AVAMAR = ("Dell support article 000063034, maximum number of instant access sessions",
           "https://www.dell.com/support/kbdoc/en-mz/000063034/vm-instant-access-restore-failed-with-error-reached-the-maximum-number-of-instant-access-sessions-allowed-on-data-domain-system?lang=de")

FACTS = [
    from_dell("A machine is started from its backup, and nothing is copied to the normal storage for that: \"This process does not copy or move any data from storage to the production datastore.\"",
              *_PAPER, _READ),
    from_dell("\"The live virtual machine is initially available for 7 days.\"", *_PAPER, _READ),
    from_dell("Up to 64 machines at the same time, with up to 118,000 requests a second for all of them together. Dell measured this on its DD9910 in February 2024.", *_SHEET, _READ),
    from_dell("The sheet before it named 64 machines and 100,000 requests for the DD9900, and says that the machines work from SSDs inside the store.", *_OLD_SHEET, _READ),
    from_dell("The 7 days are the \"default retention period\". It can be extended, and a machine that is no longer needed can be deleted.", *_MANAGE, _READ),
    from_dell("A running machine is moved to normal storage with VMware's Storage vMotion. Once the move is done, its place in the store is given up.", *_MIGRATE, _READ),
    from_dell("Leftovers of earlier starts count toward the limit until someone removes them. The article is about Avamar, another of Dell's backup programs, on the same kind of store.", *_AVAMAR, _READ),
    worked_out("118,000 requests a second for 64 machines are about 1,840 for each. That is good for most and too little for a large, busy database. Of 80 machines, 16 have to wait at first."),
    illustrative("What happens when the days run out. Dell's pages name the period and don't describe its end. The twin assumes that the machine stops and that what it wrote since is gone."),
    illustrative("The 80 machines, the new storage on the second day, the 20 and the 5, and the two buyers."),
]

#: What was built differently from product_specs/DellDataDomainInstantAccess.md, and why.
CHANGES = [
    "Dell's newer data sheet gives 118,000 requests a second on the DD9910, so the twin uses that figure and 1,840 for each machine. The spec had 100,000 and 1,560 from the older sheet. The limit of 64 "
    "is the same in both. No figure for the DD9410 was found.",
    "The question of the tour asks what must be copied back before the first 64 machines can run, so that the next beat answers it. The spec's own question is about what is still to be done, and the "
    "beats after it answer that.",
    "What happens when the seven days run out is still not described on any page that was found. The last step rests on an assumption, and the step, the facts and the tour say so.",
    "Where the changes are kept that a machine writes in the meantime was not found either. The twin doesn't claim to know.",
]
