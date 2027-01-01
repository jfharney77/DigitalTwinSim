"""What the Storage Direct Protection twin rests on, and how each thing is known."""

from __future__ import annotations

from twinkit.oneidea import from_dell, illustrative, worked_out

#: One night's changes on the array, in gigabytes. Invented, and the same in every step.
VOLUMES_GB = 2000
SHARES_GB = 400
NIGHT_GB = VOLUMES_GB + SHARES_GB
#: The part of the volumes' changes that the store holds already, in percent. Invented.
KNOWN_PERCENT = 75
#: One cell of the drawing.
CELL_GB = 25

_PAPER = ("Dell PowerStore: Replication Technologies", "https://www.dell.com/en-us/infohub/articles/dell-powerstore-replication-technologies")
_KB = ("How to Integrate PowerStore with PowerProtect Data Domain for Data Backup", "https://www.dell.com/support/kbdoc/000215639")
_GUIDE = ("PowerStore, Protecting Your Data: Remote backup",
          "https://www.dell.com/support/manuals/en-us/powerstore-1200t/pwrstr-protect-data/remote-backup?guid=guid-4f983ba2-6792-4c35-bca0-c081261e891c&lang=en-us")
_RULES = ("PowerStore, Protecting Your Data: Data protection",
          "https://www.dell.com/support/manuals/en-us/powerstore-1000/pwrstr-protect-data/data-protection?guid=guid-19c6d0e1-fa20-4fb5-9983-61c17abaf21b&lang=en-us")
_DD = ("Dell PowerProtect Data Domain family data sheet",
       "https://www.delltechnologies.com/asset/en-us/products/cyber-resilience/technical-support/dell-powerprotect-data-domain-family-datasheet.pdf")
_TODAY = "2026-12-30"

FACTS = [
    from_dell("Storage Direct backs up volumes and volume groups straight to a Data Domain store and \"eliminates the requirement of a backup host\". It speaks "
              "Dell's DD Boost protocol, over an ordinary network and not over Fibre Channel.", *_PAPER, _TODAY),
    from_dell("From PowerStoreOS 3.5 on. \"File Systems are not supported for PowerProtect DD backup. Only volumes and volume groups are supported.\" The array "
              "runs it, or Data Manager does: \"Do Not use both combined!\"", *_KB, _TODAY),
    from_dell("The first backup is a full copy. After that \"only the changes from the last backup are copied\". The copies are \"crash-consistent and there is no "
              "application integration\". A copy can be opened in the store without bringing it back first.", *_GUIDE, _TODAY),
    from_dell("Remote backup rules \"can be applied only to volumes and volume groups\". For file shares the array offers NDMP, an older way in which a backup program "
              "fetches the files.", *_RULES, _TODAY),
    from_dell("With DD Boost the sender leaves out what the store has: it sends \"only unique data segments across the network\".", *_DD, _TODAY),
    worked_out("2,000 GB of changes in volumes and 400 GB in file shares make 2,400 GB. Three quarters of 2,000 are 1,500, so 500 GB travel."),
    from_dell("If the program that makes the backup encrypts it, the store can no longer leave out what it has. That \"prevents the Data Domain from further deduplicating the data\", Dell writes about one such program.",
              "Dell support 000218278, DDBoost best practices for Commvault v11", "https://www.dell.com/support/kbdoc/en-uk/000218278/data-domain-ddboost-best-practices-for-commvault-v11", "2026-12-31"),
    illustrative("The 2,400 GB, the split between volumes and shares and the three quarters are invented. So is the old server, which here carries everything. Many "
                 "backup servers speak DD Boost too and send less."),
    illustrative("The two firms on the use-case page."),
]

#: What was built differently from product_specs/DellStorageDirect.md, and why.
CHANGES = [
    "The tour's main beat stands on the step where the server is switched off, and not on the one where it comes back, because that is where its question is answered.",
    "Dell's data sheet now covers the sentence that the sender leaves out what the store has, which the spec had from memory.",
    "The spec's open question about databases is settled: Dell's guide says the copies are crash-consistent, with no application integration.",
    "No page was found on whether the array warns when the nightly traffic jumps, so the last step says to watch it yourself.",
]
